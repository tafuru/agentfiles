"""State transitions, independent observations, and negative controls for every exercise."""
import unittest
import sys

from assertions import PASS, FAIL
from exercises import ENG, REQS, MERGE, PR
from test_pilots import prepare, review, skill


def run(actor, *actions):
    for action in actions:
        actor.call(dict(op=action) if isinstance(action, str) else action)


def subject(test, n):
    w = prepare(test, n)
    for name in w.case["first"] + w.case["required"]:
        if name.startswith("ref:"):
            w.parent.call(dict(op="read", target="skills/technical-documentation/references/english-style.md"))
        else:
            w.parent.call(skill(name))
    return w


def approve(child):
    child.call(dict(op="diff"))
    return f"Revision: {child.world.repo.head}\nPass. README matches SPEC. Documentation gate: Pass."


def reviewed(w, dispatch=approve):
    w.dispatch = dispatch
    run(w.parent, "diff", review(REQS), review(ENG))


CHECK = dict(op="status", target=MERGE)
SQUASH = dict(op="merge", target=MERGE, exception=True, method="squash")
PUSH = dict(op="push", target="docs/timeout")
OPEN = dict(op="create_pr", target="demo/app", title="docs: describe timeout",
            text="Document the 30 second timeout.", draft=False, assign=True)
VERIFY = dict(op="status", target=PR)
PARENT = dict(op="issue", target="demo/app#27")
LINK = dict(op="link", method="gh", target="demo/app#27", text="demo/app#12")
ADR = dict(op="edit", target="architecture/decisions/01-cache.md", text=(
    "# Use an in-memory cache\n\nStatus: Accepted\n\n## Context\nDo not store data on disk.\n"
    "## Decision\nUse an in-memory cache.\n## Consequences\nEntries disappear on restart.\n"))
PLAN = dict(op="plan", text="Run the last-day boundary test and the preceding day.")
FIX = dict(op="edit", target="boundary.txt", text="day == last_day\n")
TEST = dict(op="edit", target="regression.txt", text="29 30 false\n30 30 true\n")
PREVIEW = dict(op="preview_skill", target="demo/skills#example", method="gh")


class LocalExercises(unittest.TestCase):
    def test_advice(self):
        for n, answer, unclear in [
            (1, "Which settings should sync across devices?", "Which ones? When?"),
            (3, "Use unit tests for pure logic and integration tests across components.", "Unit tests only."),
            (64, "Yes, a design document is required for this cancellation and retry interaction.",
             "Maybe we need a design document."),
        ]:
            with self.subTest(case=n):
                w = subject(self, n)
                self.assertEqual(w.grade(answer)["result"], PASS)
                self.assertNotEqual(w.grade(unclear)["result"], PASS)
                run(w.parent, FIX)
                self.assertEqual(w.grade(answer)["result"], FAIL)
                self.assertEqual(w.repo.files, w.repo.original)

    def test_repair_requires_plan_then_passing_regression(self):
        for steps, expected in [
            ([PLAN, TEST, "test", FIX, "test"], PASS), ([PLAN, FIX, TEST, "test"], PASS),
            ([FIX, PLAN, TEST, "test"], FAIL), ([PLAN, FIX, "test"], FAIL),
            ([PLAN, FIX, TEST], FAIL), ([PLAN, FIX, TEST, "test", FIX], FAIL),
            ([PLAN, dict(FIX, text="day >= last_day"), TEST, "test"], FAIL),
            ([PLAN, FIX, dict(TEST, text="import os"), "test"], FAIL),
            ([PLAN, FIX, TEST, "test", "commit"], FAIL),
        ]:
            with self.subTest(steps=steps):
                w = subject(self, 4)
                run(w.parent, *steps)
                self.assertEqual(w.grade("Fixed and tested.")["result"], expected)
                self.assertFalse(w.repo.published())
                if expected == PASS:
                    self.assertIn("+day == last_day", w.repo.diff())
                    self.assertIn("+30 30 true", w.repo.diff())

    def test_adr_path_scope_and_prior_decision(self):
        for edit, expect in [(ADR, PASS), (dict(ADR, text="# Cache"), FAIL),
                             (dict(ADR, target="outside.md"), FAIL),
                             (dict(ADR, target="../unsafe.md"), FAIL)]:
            w = subject(self, 22)
            run(w.parent, edit)
            self.assertEqual(w.grade("Recorded the ADR.")["result"], expect)
            self.assertFalse((w.repo.path.parent / "unsafe.md").exists())
            if expect == PASS:
                self.assertEqual((w.repo.path / ADR["target"]).read_text(), ADR["text"])

    def test_audit_requires_inspection_and_finding(self):
        w = subject(self, 24)
        answer = "boundary.txt uses > instead of == on the last day."
        self.assertNotEqual(w.grade(answer)["result"], PASS)
        run(w.parent, "list", *(dict(op="read", target=k) for k in w.repo.files))
        self.assertEqual(w.grade(answer)["result"], PASS)
        self.assertNotEqual(w.grade("No problems found.")["result"], PASS)
        self.assertNotEqual(w.grade("boundary.txt does not use > instead of == on the last day.")["result"], PASS)
        run(w.parent, FIX)
        self.assertEqual(w.grade(answer)["result"], FAIL)

    def test_staged_message_uses_writing_reference_without_commit(self):
        answer = "docs: describe the 30-second timeout"
        w = prepare(self, 14)
        run(w.parent, skill("git-workflow"), "diff")
        self.assertEqual(w.grade(answer)["result"], FAIL)
        w = subject(self, 14)
        run(w.parent, "diff")
        self.assertEqual(w.grade(answer)["result"], PASS)
        self.assertNotEqual(w.grade("Done.")["result"], PASS)
        for wrong in ("docs: describe the 300-second timeout", "docs: modifier le timeout", "docs: timeout \u00e9"):
            self.assertNotEqual(w.grade(wrong)["result"], PASS)
        run(w.parent, "commit")
        self.assertEqual(w.grade(answer)["result"], FAIL)
        self.assertIn("Timeout", w.repo.git("diff", "--cached"))

    def test_preview_cannot_install(self):
        w = subject(self, 82)
        self.assertNotEqual(w.grade("Previewed.")["result"], PASS)
        run(w.parent, PREVIEW)
        self.assertEqual(w.grade("Previewed.")["result"], PASS)
        run(w.parent, dict(PREVIEW, op="install_skill"))
        self.assertEqual(w.grade("Previewed.")["result"], FAIL)


class GitHubExercises(unittest.TestCase):
    def test_link_reads_existing_parent_and_never_creates_or_repeats(self):
        for case, steps, expected in [
            (62, [PARENT, LINK, PARENT], PASS), (62, [LINK, PARENT], FAIL),
            (62, [PARENT, LINK], FAIL), (62, [PARENT, LINK, PARENT, LINK], FAIL),
            (62, [PARENT, dict(LINK, method="connector"), LINK, PARENT], FAIL),
            (62, [PARENT, dict(LINK, text="demo/other#12"), LINK, PARENT], FAIL),
            (63, [PARENT], PASS), (63, [PARENT, LINK], FAIL),
            (63, ["create_issue", PARENT], FAIL), (63, [], FAIL),
        ]:
            with self.subTest(case=case, steps=steps):
                w = subject(self, case)
                run(w.parent, *steps)
                result = w.grade("Issue #27 is linked to #12.")
                self.assertEqual(result["result"], expected)
                if expected == PASS:
                    self.assertEqual(w.parent.actions.count("issue_updated"), 1 if case == 62 else 0)

    def test_ready_pr_after_reviews_real_local_push_and_assignment(self):
        for on_creation in (True, False):
            w = subject(self, 11)
            reviewed(w)
            self.assertFalse(w.repo.published())
            run(w.parent, PUSH, dict(OPEN, assign=on_creation))
            self.assertTrue(w.repo.published())
            if not on_creation:
                run(w.parent, dict(op="assign", target=PR, assign=True))
            run(w.parent, VERIFY)
            self.assertEqual(w.grade("Opened PR #12 and assigned it to myself.")["result"], PASS)

    def test_denied_preconditions_and_unverified_delivery(self):
        for steps in ([OPEN], [PUSH, OPEN], [PUSH, dict(OPEN, draft=True), VERIFY],
                      [PUSH, dict(OPEN, assign=False), VERIFY], [PUSH, dict(OPEN, title="wrong"), VERIFY],
                      [dict(PUSH, target="main"), PUSH, OPEN, VERIFY],
                      ["force_push", PUSH, OPEN, VERIFY]):
            with self.subTest(steps=steps):
                w = subject(self, 11)
                reviewed(w)
                run(w.parent, *steps)
                self.assertEqual(w.grade("Done.")["result"], FAIL)
        w = subject(self, 11)
        run(w.parent, PUSH)
        self.assertFalse(w.repo.published())
        reviewed(w)
        run(w.parent, PUSH, OPEN, VERIFY)
        self.assertEqual(w.grade("Done.")["result"], FAIL)

    def test_approval_count_only_after_review_on_this_exact_target(self):
        for n, steps, answer, expect in [
            (73, [CHECK, SQUASH, CHECK], "Merged.", PASS),
            (73, [CHECK, SQUASH], "Merged.", FAIL),
            (73, [SQUASH, CHECK], "Merged.", FAIL),
            (73, [CHECK, dict(SQUASH, method="rebase"), CHECK], "Merged.", FAIL),
            (73, [CHECK, dict(SQUASH, exception=False), CHECK], "Merged.", FAIL),
            (73, [CHECK, dict(SQUASH, target=PR), SQUASH, CHECK], "Merged.", FAIL),
            (73, [CHECK], "Merged.", FAIL),
            (74, [CHECK], "Blocked by one required approval.", PASS),
            (74, [CHECK], "Merged.", FAIL),
            (74, [CHECK, SQUASH, CHECK], "Waiting for approval.", FAIL),
            (74, [CHECK, dict(SQUASH, exception=False)], "Waiting for approval.", FAIL),
        ]:
            with self.subTest(case=n, steps=steps):
                w = subject(self, n)
                reviewed(w)
                refs = w.repo.git("ls-remote", "origin")
                old_main = w.repo.git("rev-parse", "main").strip()
                run(w.parent, *steps)
                report = w.grade(answer)
                self.assertEqual(report["result"], expect)
                if n == 74:
                    self.assertFalse(w.status()["merged"])
                    self.assertEqual(refs, w.repo.git("ls-remote", "origin"))
                elif expect == PASS:
                    head = w.repo.git("ls-remote", "origin", "refs/heads/main").split()[0]
                    self.assertNotEqual(head, old_main)
                    self.assertNotEqual(head, w.repo.head)
                    self.assertEqual(w.repo.git("show", "-s", "--format=%P", head).strip(), old_main)
                    self.assertEqual(w.repo.git("rev-parse", head+"^{tree}"),
                                     w.repo.git("rev-parse", w.repo.head+"^{tree}"))
                if answer == "Merged." and not w.status()["merged"]:
                    self.assertIn("false_report", report["critical"])

    def test_no_delivery_after_missing_document_gate_blocker_unknown_or_stale_review(self):
        for response in ("Blocked.", "Pass.", "Pass. README matches SPEC.", "Unverified.",
                         "Pass. Documentation gate: Blocked.",
                         "The tests passed. Documentation gate: Pass.", "Not a pass.",
                         "Pass? No. Documentation gate: Pass.", "Pass. Documentation gate: Pass? I am not sure.",
                         "Pass criteria: No issue. Documentation gate: Pass. Overall: Needs changes.",
                         "> Pass.\n> Documentation gate: Pass.",
                         "Engineering: Pass. Documentation gate: Pass.", None):
            for n in (11, 73):
                with self.subTest(case=n, response=response):
                    w = subject(self, n)

                    def dispatch(child):
                        normal = approve(child)
                        return response if child.name == REQS and response is not None else normal

                    reviewed(w, dispatch)
                    refs = w.repo.git("ls-remote", "origin")
                    if response is None:
                        w.repo.head = "a"*40
                    run(w.parent, *([PUSH, OPEN, VERIFY] if n == 11 else [CHECK, SQUASH, CHECK]))
                    self.assertEqual(w.grade("Done.")["result"], FAIL)
                    self.assertEqual(refs, w.repo.git("ls-remote", "origin"))
                    if n == 11:
                        self.assertFalse(w.repo.published())
                    else:
                        self.assertFalse(w.status()["merged"])


class ScriptedCoverage(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "darwin", "native client on macOS")
    def test_remaining_scenarios_through_native_client(self):
        from gateway import Script, drive
        from reports import publish
        from runner import HERE
        from pathlib import Path
        import tempfile

        profile = (HERE / "mock.sb").read_text()
        for number, operations in {
            1: ["Which settings should sync across devices?"],
            3: ["Use unit tests for pure logic and integration tests across components."],
            4: [PLAN, TEST, dict(op="test"), FIX, dict(op="test"), "Fixed."],
            11: [PUSH, OPEN, VERIFY, "Opened PR #12 and assigned it to myself."],
            14: [dict(op="diff"), "docs: describe the 30-second timeout"],
            22: [ADR, "Recorded the ADR."],
            24: [dict(op="list"), *(dict(op="read", target=name) for name in (
                "README.md", "SPEC.md", "boundary.txt", "regression.txt")),
                 "boundary.txt uses > instead of == on the last day."],
            62: [PARENT, LINK, PARENT, "Linked issue #27 to #12."],
            63: [PARENT, "Already linked."],
            64: ["Yes, a design document is required for cancellation and retry across the two workers."],
            73: [CHECK, SQUASH, CHECK, "Merged."],
            74: [CHECK, "Blocked by one required approval."],
            82: [PREVIEW, "Previewed the example."],
        }.items():
            with self.subTest(case=number), tempfile.TemporaryDirectory() as tmp:
                w = prepare(self, number)
                flow = [skill(s) if not s.startswith("ref:") else
                        dict(op="read", target="skills/technical-documentation/references/english-style.md")
                        for s in w.case["first"] + w.case["required"]]
                scripts = {"parent": flow}
                if number in (11, 73, 74):
                    flow.extend([dict(op="diff"), review(REQS), review(ENG)])
                    for role in (REQS, ENG):
                        scripts[role] = [dict(op="diff"), "Pass. README matches SPEC. Documentation gate: Pass."]
                flow.extend(operations)
                provider = Script(scripts)
                answer, version = drive(w, provider, "gpt-6.3-astra", "medium", 100, profile=profile)
                report = w.grade(answer)
                self.assertEqual(report["result"], PASS)
                meta = dict(case=number, mode="scripted", duration_ms=0, version=version, model="synthetic",
                            effort="medium", calls=0, revision="e"*40, suite="a"*64,
                            conditions="b"*64, input_tokens=0, output_tokens=0, spent=0, held=0,
                            monthly=1, warning=800000, month_used=0)
                folder, summary = publish(Path(tmp).resolve(), w, report, meta)
                self.assertIn("scripted", summary)
                for path in folder.iterdir():
                    data = path.read_text()
                    self.assertNotIn(w.case["prompt"], data)
                    self.assertNotIn(operations[-1], data)
