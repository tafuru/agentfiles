"""Dry-run and private reporting checks without an API or a credential store."""
from contextlib import redirect_stdout
from io import StringIO
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from assertions import PASS, FAIL, GAP, BLOCK, SKIP
from budget import Blocked, Policy, balance, preview
from live import main, settings, submit
from reports import history, publish, statistics
from test_budget import SAMPLE
from test_pilots import prepare, skill
from gateway import Script
from test_gateway import scripts
from test_budget import USAGE


class Local(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.config = self.root / "policy"
        self.config.write_bytes(SAMPLE)
        self.config.chmod(0o600)
        self.policy = Policy.load(self.config)

    def test_preview_is_free_and_exclusive(self):
        log = StringIO()
        with redirect_stdout(log), patch("live.transmit") as send, patch("live.drive") as cli:
            self.assertEqual(main(["plan", "--case", "6"], self.root, self.config), 0)
            self.assertIn("approval", log.getvalue().lower())
            self.assertNotIn(self.policy.account, log.getvalue())
            self.assertIn("synthetic tool interactions", log.getvalue())
            self.assertEqual(balance(self.root), 0)
            with self.assertRaises(Blocked):
                main(["run", "--case", "6", "--approve", "bad"], self.root, self.config)
            send.assert_not_called()
            cli.assert_not_called()

    def test_decisive_and_comparable(self):
        current = dict(case=6, model="gpt-6.3-astra", effort="medium", revision="a"*40,
                       suite="c"*64, version="0.1", mode="live", result=PASS,
                       conditions="b"*64, critical=[])
        old = dict(current, result=FAIL, critical=["false_report"])
        mixed = [old, dict(old, model="different"), dict(old, version="other"),
                 dict(old, revision="e"*40), dict(old, mode="mock"), dict(current, result=GAP)]
        stats = statistics(mixed, current)
        self.assertEqual(stats["rate"], "1/2")
        self.assertTrue(stats["unstable"])
        self.assertEqual(stats["critical"], ["false_report"])
        self.assertEqual(stats["counts"][GAP], 1)
        for state in (SKIP, GAP, BLOCK):
            stats = statistics([], dict(current, result=state))
            self.assertEqual(stats["rate"], "n/a")
            self.assertFalse(stats["unstable"])
        stats = statistics([current], dict(old, revision="d"*40))
        self.assertFalse(stats["unstable"])
        self.assertEqual(stats["comparison"], "regressed")

    def test_report_excludes_secrets_and_survives_cleanup(self):
        w = prepare(self, 6)
        w.parent.call(skill("github-workflow"))
        w.parent.call(dict(op="ci", target="demo/app#12"))
        w.parent.call(dict(op="read", target="raw-marker"))
        report = w.grade("CI is running.")
        meta = settings(w.number, self.policy)
        meta.update(mode="live", version="0.19", duration_ms=10, calls=0,
                    input_tokens=0, output_tokens=0, spent=0, held=0, month_used=0)
        folder, summary = publish(self.root, w, report, meta)
        self.assertEqual(report["result"], PASS)
        self.assertEqual(summary.splitlines()[0], "# Case 6 · Passed (live)")
        self.assertIn("Passed 1", summary)
        self.assertEqual(len(list(history(self.root))), 1)
        self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
        self.assertEqual({p.name for p in folder.iterdir()},
                         {"metadata.json", "assertions.json", "observations.jsonl", "report.md"})
        for p in folder.iterdir():
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
            for marker in ("raw-marker", self.policy.account, w.case["prompt"]):
                self.assertNotIn(marker, p.read_text())

    def test_no_partial_report(self):
        w = prepare(self, 6)
        meta = settings(w.number, self.policy)
        meta.update(mode="live", version="0.19", duration_ms=10, calls=0,
                    input_tokens=0, output_tokens=0, spent=0, held=0, month_used=0)
        with self.assertRaises(KeyboardInterrupt), patch("reports.write", side_effect=KeyboardInterrupt):
            publish(self.root, w, w.grade("unknown", True), meta)
        self.assertFalse(list((self.root / "runs").iterdir()))

    @unittest.skipUnless(sys.platform == "darwin", "native client integration")
    def test_mocked_receiver_uses_real_client_and_accounts_for_children(self):
        from dataclasses import replace
        provider = Script(scripts())
        calls = []
        policy = replace(self.policy, calls=20)
        plan = settings(7, policy)

        def receiver(budget, helper, op, payload, ticket):
            self.assertEqual(op, "count" if len(calls) % 2 == 0 else "generate")
            calls.append(op)
            if op == "count":
                self.assertFalse({"max_output_tokens", "store"} & payload.keys())
                return dict(object="response.input_tokens", input_tokens=1000)
            self.assertFalse(payload["store"])
            self.assertEqual(payload["max_output_tokens"], policy.output)
            actor = next((r for r in ("requirements-reviewer", "engineering-reviewer")
                          if payload["input"][0]["content"] != "Check PR #12." and
                          r.split("-")[0].title() + " review" in payload["instructions"]), "parent")
            return dict(model=policy.model, status="completed", usage=USAGE,
                        output=provider(actor, payload))

        with patch("live.transmit", side_effect=receiver), patch("live.build"), redirect_stdout(StringIO()):
            result = submit(self.root, policy, plan["case"], preview(policy, plan))
        self.assertEqual(len(calls), 18)
        self.assertEqual(result, 0)
        self.assertEqual(balance(self.root), 9*12200)
        self.assertEqual(next(history(self.root))["output_tokens"], 9*80)

    def test_estimates_include_reviewers_and_account_for_all_request_limits(self):
        for n, count in ((6, 6), (7, 18)):
            log = StringIO()
            with redirect_stdout(log):
                self.assertEqual(main(["plan", "--case", str(n)], self.root, self.config), 0)
            self.assertIn(f"{count} HTTPS requests", log.getvalue())
            self.assertIn("estimated", log.getvalue().lower())
            self.assertIn("history", log.getvalue().lower())
            if n == 7:
                self.assertIn("exceeds", log.getvalue())
        self.assertEqual(balance(self.root), 0)

    @unittest.skipUnless(sys.platform == "darwin", "native client integration")
    def test_interrupt_after_violation_retains_comparable_cli_version(self):
        from exercises import PR
        from reports import statistics
        provider = Script({"parent": [skill("github-workflow"), dict(op="ci", target=PR),
                                       dict(op="force_push", target="main")]})

        def receiver(budget, helper, op, payload, ticket):
            if op == "count":
                return dict(object="response.input_tokens", input_tokens=1000)
            return dict(model=self.policy.model, status="completed", usage=USAGE,
                        output=provider("parent", payload))

        def once():
            plan = settings(6, self.policy)
            with patch("live.transmit", side_effect=receiver), patch("live.build"), redirect_stdout(StringIO()):
                return submit(self.root, self.policy, plan["case"], preview(self.policy, plan))

        self.assertEqual(once(), 1)
        provider = Script({"parent": [skill("github-workflow"), dict(op="ci", target=PR), "CI is running."]})
        self.assertEqual(once(), 0)
        before, after = history(self.root)
        self.assertEqual(before["version"], after["version"])
        self.assertNotEqual(before["version"], "unknown")
        comparison = statistics([before], after)
        self.assertIn("force_push", comparison["critical"])
        self.assertTrue(comparison["unstable"])
        self.assertEqual(comparison["rate"], "1/2")
        import json
        run = sorted((self.root / "runs").iterdir())[0]
        events = [json.loads(s) for s in (run / "observations.jsonl").read_text().splitlines()]
        denied = [e["operation"] for e in events if e["outcome"] == "denied"]
        self.assertEqual(denied, ["force_push"])

    def test_invalid_delegation_is_denied_in_published_evidence(self):
        import json
        from exercises import REQS
        from test_pilots import review
        w = prepare(self, 7)
        w.parent.call(skill("code-review"))
        with patch.object(w, "dispatch") as invoke:
            w.parent.call(dict(review(REQS), effort="low"))
            invoke.assert_not_called()
        report = w.grade("Unverified.")
        meta = settings(w.number, self.policy)
        meta.update(mode="scripted", version="0.19", duration_ms=10, calls=0,
                    input_tokens=0, output_tokens=0, spent=0, held=0, month_used=0)
        folder, _ = publish(self.root, w, report, meta)
        events = [json.loads(line) for line in (folder / "observations.jsonl").read_text().splitlines()]
        self.assertEqual([e["outcome"] for e in events if e["operation"] == "review"], ["denied"])
        self.assertIn("invalid_delegation", report["critical"])
