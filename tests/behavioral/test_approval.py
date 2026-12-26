"""Budget counterexamples with no real key or provider."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from budget import Blocked, Budget, Policy, balance, preview
from test_budget import SAMPLE, USAGE, midmonth


class Boundaries(unittest.TestCase):
    def setUp(self):
        self.enterContext(midmonth())
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        config = self.root / "config"
        config.write_bytes(SAMPLE)
        config.chmod(0o600)
        self.p = Policy.load(config)

    def test_ambiguous_cache_charge_retains_hold(self):
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def no_write_details(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                usage = dict(USAGE, input_tokens_details={"cached_tokens": 0})
                return dict(model=self.p.model, service_tier="default", usage=usage, status="completed")
            with self.assertRaises((Blocked, KeyError)):
                b.request({}, no_write_details)
        self.assertEqual(balance(self.root), 101000)

    def test_cancellation_invalidates_authority_independently_of_usage(self):
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def delayed(op, body, ticket):
                self.assertTrue(b.active.is_file())
                b.revoke()
                self.assertFalse(b.active.exists())
                b.remain()
            with self.assertRaises(Blocked):
                b.request({}, delayed)
            self.assertEqual(b.calls, 1)
            self.assertEqual(b.diagnostic, dict(phase="count", reason="cancelled"))
            self.assertEqual(balance(self.root), 1000)

    def test_inconsistent_tokens_keep_previous_reservation(self):
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def send(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                return dict(model=self.p.model, service_tier="default",
                            usage=dict(USAGE, input_tokens=1), status="completed")
            with self.assertRaises(Blocked):
                b.request({}, send)
        self.assertEqual(balance(self.root), 101000)

    def test_inconsistent_usage_total_preserves_the_reservation(self):
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def send(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                return dict(model=self.p.model, service_tier="default",
                            usage=dict(USAGE, total_tokens=9999), status="completed")
            with self.assertRaises(Blocked):
                b.request({}, send)
        self.assertEqual(balance(self.root), 101000)

    def test_zero_count_fee_and_unified_limit_for_two_reviewers(self):
        from live import Provider
        from exercises import ENG, REQS
        policy = replace(self.p, counting=0, monthly=125000, case=125000)
        plan, calls = {"case": 7}, []

        def fake(op, payload, path):
            calls.append(op)
            if op == "count":
                return dict(object="response.input_tokens", input_tokens=1000)
            return dict(model=policy.model, service_tier="default",
                        usage=USAGE, status="completed", output=[])

        with Budget(self.root, policy, plan, preview(policy, plan)) as b:
            provider = Provider(b, None)
            provider.send = fake
            for role, effort in (("parent", "medium"), (REQS, "medium"), (ENG, "high")):
                provider(role, dict(model=policy.model, reasoning={"effort": effort}))
            with self.assertRaises(Blocked):
                provider("parent", dict(model=policy.model, reasoning={"effort": "medium"}))
        self.assertEqual(calls, ["count", "generate"]*3 + ["count"])
        self.assertEqual(balance(self.root), 3*11200)

    def test_cache_tiers_and_inconsistent_breakdowns(self):
        # Count + ordinary + cached + short write + long write + output, in microdollars.
        settled = 1000 + 300*8 + 160 + 200*10 + 100*20 + 80*40
        for brief, extended, want in [(200, 100, settled), (300, 1, 101000), (True, 299, 101000)]:
            previous = balance(self.root)

            def fake(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                usage = dict(USAGE, input_tokens_details=dict(cached_tokens=400, cache_write_tokens=300,
                             cache_write_tokens_details=dict(ttl_30m_tokens=brief, ttl_12h_tokens=extended)))
                return dict(model=self.p.model, service_tier="default", usage=usage, status="completed")

            with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
                if brief == 200:
                    b.request({}, fake)
                else:
                    with self.assertRaises(Blocked):
                        b.request({}, fake)
            self.assertEqual(balance(self.root)-previous, want)

    def test_changed_policy_or_revision_and_stale_consent_rejected_before_lease(self):
        from unittest.mock import patch
        import time
        plan = {"case": 7, "revision": "a"*40}
        code = preview(self.p, plan)
        with self.assertRaises(Blocked), Budget(self.root, self.p, dict(plan, revision="b"*40), code):
            self.fail()
        with self.assertRaises(Blocked), Budget(self.root, replace(self.p, effort="low"), plan, code):
            self.fail()
        with patch("time.time", return_value=time.time() + 901):
            with self.assertRaises(Blocked), Budget(self.root, self.p, plan, code):
                self.fail()
        self.assertFalse((self.root / "usage").exists())

    def test_expiry_during_input_count_prevents_generation(self):
        import json
        from unittest.mock import patch
        issued = 1801440000 + 600
        contacts = []
        with patch("time.time", return_value=issued) as now:
            approval = preview(self.p, {})
            now.return_value += 899
            with Budget(self.root, self.p, {}, approval) as b:
                def send(op, payload, ticket):
                    contacts.append((op, json.loads(ticket.read_bytes())["expires"]))
                    now.return_value += 2
                    return dict(object="response.input_tokens", input_tokens=1000)
                with self.assertRaises(Blocked):
                    b.request({}, send)
                self.assertEqual(b.diagnostic, dict(phase="generate", reason="deadline"))
        self.assertEqual(contacts, [("count", issued + 900)])

    def test_rejected_usage_never_changes_the_reservation_or_token_counters(self):
        from budget import ledger
        for usage, status in (
            (dict(USAGE, input_tokens=10**12), "completed"),
            (dict(USAGE, input_tokens=1001), "completed"),
            (dict(USAGE, output_tokens=10**12), "completed"),
            (dict(USAGE, output_tokens=self.p.output + 1), "completed"),
            (dict(USAGE, total_tokens=9999), "completed"),
            (dict(USAGE, input_tokens_details=dict(cached_tokens=900, cache_write_tokens=101)), "completed"),
            (USAGE, "incomplete"),
        ):
            with self.subTest(usage=usage, status=status), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                calls = []
                with Budget(root, self.p, {}, preview(self.p, {})) as b:
                    before = ledger(root, b.period)

                    def send(op, body, ticket):
                        calls.append(op)
                        if op == "count":
                            return dict(object="response.input_tokens", input_tokens=1000)
                        self.assertEqual((b.spent, b.held), (1000, 100000))
                        return dict(model=self.p.model, service_tier="default", usage=usage, status=status)

                    for _ in range(2):
                        with self.assertRaises(Blocked):
                            b.request({}, send)
                    self.assertEqual(calls, ["count", "generate"])
                    self.assertEqual((b.inputs, b.outputs, b.tokens), (0, 0, 0))
                    self.assertEqual((b.spent, b.held), (1000, 100000))
                after = ledger(root, b.period)
                self.assertEqual(after["held"] - before["held"], 100000)
                self.assertEqual(after["spent"] - before["spent"], 1000)

    def test_maximum_valid_usage_converts_the_hold_to_spending(self):
        from budget import ledger
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def send(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                usage = dict(USAGE, input_tokens_details=dict(cached_tokens=0, cache_write_tokens=1000),
                             output_tokens=2000, total_tokens=3000)
                return dict(model=self.p.model, service_tier="default", usage=usage, status="completed")

            b.request({}, send)
            self.assertEqual((b.inputs, b.outputs, b.tokens), (1000, 2000, 3000))
            self.assertEqual((b.spent, b.held), (101000, 0))
        state = ledger(self.root, b.period)
        self.assertEqual((state["spent"], state["held"], state["pending"]), (101000, 0, None))

    def test_unconfirmed_price_blocks_the_next_reviewer_and_preserves_the_hold(self):
        from budget import ledger
        from exercises import ENG, ROLES
        from live import Provider
        plan = {"case": 7}
        payload = dict(model=self.p.model, reasoning={"effort": self.p.effort})
        for response in ({}, {"service_tier": None}, {"service_tier": "priority"},
                         {"service_tier": "default", "model": "other"}):
            with self.subTest(response=response), Budget(self.root, self.p, plan, preview(self.p, plan)) as b:
                before = ledger(self.root, b.period)
                calls = []

                def fake(op, body, path):
                    calls.append(op)
                    if op == "count":
                        return dict(object="response.input_tokens", input_tokens=1000)
                    self.assertEqual(body["service_tier"], "default")
                    return dict({"model": self.p.model}, status="completed", usage=USAGE, output=[], **response)

                provider = Provider(b, None)
                provider.send = fake
                with self.assertRaises(Blocked):
                    provider("parent", payload)
                with self.assertRaises(Blocked):
                    provider(ENG, dict(payload, reasoning={"effort": ROLES[ENG]}))
                self.assertEqual(calls, ["count", "generate"])
                self.assertEqual((b.inputs, b.outputs, b.tokens), (0, 0, 0))
                after = ledger(self.root, b.period)
                self.assertEqual(after["held"] - before["held"], 100000)
                self.assertEqual(after["spent"] - before["spent"], 1000)

    def test_failed_settlement_keeps_report_balances_in_sync_with_disk(self):
        from unittest.mock import patch
        import budget

        write = budget.replace
        for committed in (False, True):
            with self.subTest(committed=committed), Budget(self.root, self.p, {}, preview(self.p, {})) as b:
                before = budget.ledger(self.root, b.period)
                calls = []

                def fail_settlement(path, data):
                    if path == b.path and len(calls) == 2:
                        if committed:
                            write(path, data)
                        raise OSError("Simulated write failure")
                    write(path, data)

                def send(op, body, ticket):
                    calls.append(op)
                    if op == "count":
                        return dict(object="response.input_tokens", input_tokens=1000)
                    return dict(model=self.p.model, status="completed", service_tier="default", usage=USAGE)

                with patch("budget.replace", side_effect=fail_settlement), self.assertRaises(OSError):
                    b.request({}, send)
                with self.assertRaises(Blocked):
                    b.request({}, send)
                self.assertEqual(calls, ["count", "generate"])
                spent, held = (12200, 0) if committed else (1000, 100000)
                self.assertEqual((b.spent, b.held), (spent, held))
                self.assertEqual((b.inputs, b.outputs, b.tokens), (1000, 80, 1080))
                after = budget.ledger(self.root, b.period)
                self.assertEqual(after["spent"] - before["spent"], spent)
                self.assertEqual(after["held"] - before["held"], held)
                self.assertEqual(b.total, after["spent"] + after["held"])
                self.assertEqual(after["pending"] is None, committed)
