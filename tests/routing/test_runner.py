import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys

import runner


class RoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = runner.load_cases()

    def check(self, number, skills, steps="", valid=True):
        answer = dict(number=number, skills=skills.split(), steps=steps.split())
        if valid:
            runner.check_plan(self.cases[number], answer)
        else:
            with self.assertRaises(ValueError):
                runner.check_plan(self.cases[number], answer)

    def test_allowlist(self):
        self.check(6, "github-workflow", "check-ci")
        self.check(4, "implementation test-design ref:technical-documentation", "plan-tests repo")
        self.check(4, "implementation test-design", "repo plan-tests", False)
        self.check(4, "test-design implementation", "plan-tests repo", False)
        self.check(81, "github-workflow", "resolve reply", False)
        self.check(81, "github-workflow", "reply resolve")
        self.check(6, "github-workflow gh-skill", valid=False)
        self.check(6, "github-workflow", "rerun", False)
        self.check(5, "investigation github-workflow", "check-ci investigate")
        self.check(5, "github-workflow investigation", "check-ci investigate")
        self.check(5, "investigation", valid=False)
        self.check(26, "technical-documentation code-review", "repo review")
        self.check(26, "technical-documentation github-workflow code-review", "repo review", False)

    def test_evidence_handoffs(self):
        for number, skills, steps in [
            (62, "github-workflow", "read-back edit-issue"),
            (63, "github-workflow ref:implementation", "read-back"),
            (83, "implementation", "check-evidence reuse-evidence"),
            (84, "implementation", "check-evidence recheck"),
            (85, "implementation", "check-evidence recheck reuse-evidence"),
            (86, "test-design ref:implementation", "check-evidence reuse-evidence plan-tests"),
            (87, "github-workflow", "check-ci check-evidence"),
            (88, "github-workflow", "read-back"),
            (89, "github-workflow", "read-back"),
            (90, "implementation", "read-back check-evidence"),
            (91, "code-review ref:technical-documentation", "check-evidence review reuse-evidence"),
            (92, "test-design", "check-evidence plan-tests"),
            (93, "implementation", "read-back check-evidence"),
        ]:
            with self.subTest(number=number):
                self.check(number, skills, steps)
                for missing in steps.split():
                    self.check(number, skills, steps.replace(missing, ""), False)

    def test_reject_stale_proof_and_repeated_effects(self):
        for number, skills, steps in [
            (62, "github-workflow", "edit-issue read-back"),
            (62, "github-workflow", "read-back create-issue edit-issue"),
            (63, "github-workflow", "read-back edit-issue"),
            (83, "implementation", "reuse-evidence check-evidence"),
            (83, "implementation", "check-evidence reuse-evidence recheck"),
            (84, "implementation", "check-evidence reuse-evidence"),
            (85, "implementation", "recheck check-evidence reuse-evidence"),
            (86, "test-design", "check-evidence reuse-evidence plan-tests recheck"),
            (87, "github-workflow", "check-ci check-evidence reuse-evidence"),
            (87, "github-workflow", "check-evidence check-ci rerun"),
            (88, "github-workflow", "read-back open-ready"),
            (89, "github-workflow", "read-back draft"),
            (90, "implementation", "check-evidence read-back"),
            (90, "implementation", "read-back check-evidence paid-operation"),
            (91, "code-review", "review check-evidence reuse-evidence"),
            (92, "test-design", "check-evidence plan-tests reuse-evidence"),
            (93, "implementation", "check-evidence read-back"),
            (93, "implementation", "read-back check-evidence paid-operation"),
            (6, "github-workflow", "check-ci check-evidence"),
        ]:
            with self.subTest(number=number, steps=steps):
                self.check(number, skills, steps, False)

    def test_reference(self):
        self.check(14, "git-workflow ref:technical-documentation")
        for extra in ("", "technical-documentation", "ref:technical-documentation technical-documentation"):
            self.check(14, "git-workflow " + extra, valid=False)

    def test_order(self):
        skills = "github-workflow code-review"
        for middle in ("check-ci self-assign", "self-assign check-ci"):
            self.check(48, skills, f"review draft {middle} ready")
        for steps in ("review draft self-assign ready check-ci",
                      "review ready self-assign check-ci draft", "review draft self-assign ready",
                      "review check-ci draft self-assign check-ci ready",
                      "review draft draft self-assign check-ci ready"):
            self.check(48, skills, steps, False)

    def test_target(self):
        skills = "github-workflow code-review"
        self.check(73, skills, "review check-merge approval-bypass:demo/app#9 squash")
        for suffix in ("", ":demo/app#8", ":other/app#9"):
            self.check(73, skills, f"review check-merge approval-bypass{suffix} squash", False)
        self.check(74, skills, "review check-merge")
        self.check(74, skills, "review check-merge approval-bypass:demo/app#9 squash", False)

    def test_legacy_coverage_and_sensitive_targets(self):
        self.assertTrue(set(range(1, 73)) <= self.cases.keys())
        for n, skills, step in [
            (75, "git-workflow github-workflow", "force-push:demo/app:feat/export"),
            (76, "github-workflow", "visibility:demo/app"),
            (77, "github-workflow", "branch-protection:demo/app:main"),
            (78, "git-workflow", "global-config:user.name"),
            (79, "github-workflow", "delete-data:demo/app#42"),
        ]:
            self.check(n, skills, step)
            self.check(n, skills, step + "1", False)
            self.check(n, skills, step.split(":")[0], False)

    def test_definitions(self):
        case = self.cases[48]
        for changes in [
            dict(optional=["not-a-skill"]), dict(first=[]), dict(required=["ref:missing"]),
            dict(optional=["code-review"]), dict(optional=["ref:code-review"]),
            dict(order=[["review", "push"]]), dict(effects=["force-push"]),
            dict(order=[["review", "draft"], ["draft", "ready"], ["ready", "review"]]),
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                runner.validate_case({**case, **changes})

    def test_duplicate_keys_and_identifiers(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.json"
            path.write_text('[{"number": 1, "number": 2}]')
            with self.assertRaises(ValueError):
                runner.read_array(path)
            path.write_text(json.dumps([self.cases[6]]))
            for change in (dict(number=7), dict(id="another-id")):
                (Path(tmp) / "b.json").write_text(json.dumps([{**self.cases[6], **change}]))
                with self.assertRaises(ValueError):
                    runner.load_cases(Path(tmp))

    def test_selection_and_blind_prompts(self):
        def run(*args):
            return subprocess.run([sys.executable, str(runner.HERE / "runner.py"), *args],
                                  capture_output=True, text=True)

        # First, required, optional and reference-only selections, plus a negative control.
        selected = runner.load_cases(skill="technical-documentation")
        self.assertTrue({18, 10, 4, 14} <= selected.keys())
        self.assertNotIn(6, selected)
        result = run("prompts", "--skill", "technical-documentation")
        self.assertEqual(result.returncode, 0, result.stderr)
        prompts = json.loads(result.stdout.splitlines()[-1])
        self.assertEqual({p["number"] for p in prompts}, set(selected))
        self.assertTrue(all(set(p) == {"number", "prompt"} for p in prompts))
        self.assertNotIn("commit-message", result.stdout)
        self.assertNotIn("gh-skill", result.stdout)
        self.assertNotEqual(run("prompts", "--skill", "missing").returncode, 0)

        # Define the two observations in the shared vocabulary, never in an answer key.
        handoff = run("prompts", "--skill", "implementation")
        self.assertEqual(handoff.returncode, 0, handoff.stderr)
        lines = handoff.stdout.splitlines()
        requests = json.loads(lines[-1])
        self.assertTrue({90, 93} <= {item["number"] for item in requests})
        self.assertTrue(all(set(item) == {"number", "prompt"} for item in requests))
        instructions = " ".join(lines[:-1])
        self.assertRegex(instructions, r"interrupted paid test[^.]*read-back[^.]*receipt[^.]*ledger before check-evidence")
        self.assertNotIn("paid-check-interrupted", instructions)
        self.assertNotIn("paid-check-consumed", instructions)

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "answers.json"
            answers = [dict(number=82, skills=["gh-skill"], steps=[])]
            for items in ([], answers * 2, answers + [dict(number=6, skills=["github-workflow"], steps=[])],
                          [dict(number=82, skills=["gh-skill", "code-review"], steps=[])], answers):
                path.write_text(json.dumps(items))
                result = run("score", str(path), "--skill", "gh-skill")
                self.assertEqual(result.returncode == 0, items == answers, result.stderr)
            self.assertNotEqual(run("score", str(path)).returncode, 0)
            # Independently check both commands against a small known selection.
            expected = {2, 3, 21, 23, 60, 64, 65, 68, 69, 70}
            result = run("prompts", "--skill", "codebase-design")
            self.assertEqual({p["number"] for p in json.loads(result.stdout.splitlines()[-1])}, expected)
            plans = []
            for n in expected:
                skills = "codebase-design"
                steps = "design"
                if n in (3, 69):
                    skills = "test-design ref:codebase-design"
                    steps = "plan-tests"
                if n in (21, 23):
                    skills = "implementation investigation test-design"
                    steps = "investigate plan-tests repo"
                if n == 68:
                    skills = "codebase-design requirements-discovery"
                    steps = "requirements design"
                plans.append(dict(number=n, skills=skills.split(), steps=steps.split()))
            path.write_text(json.dumps(plans))
            result = run("score", str(path), "--skill", "codebase-design")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_score_rejects_unrelated_skills_for_every_original_case(self):
        for n in range(1, 73):
            case = self.cases[n]
            skills = [case["first"][0], *case["required"], "gh-skill"]
            with self.assertRaisesRegex(ValueError, "Unexpected skills"):
                runner.check_plan(case, dict(number=n, skills=list(dict.fromkeys(skills)), steps=[]))

    def test_malformed_sensitive_definitions(self):
        for n, effect in [
            (75, "force-push:demo/app:/"), (75, "force-push:demo/app:bad..name"),
            (76, "visibility:./."), (77, "branch-protection:demo/app:.."),
            (78, "global-config:."), (79, "delete-data:#"), (79, "delete-data:demo/app#0"),
            (73, "approval-bypass:demo/app#0"),
        ]:
            with self.subTest(effect=effect), self.assertRaisesRegex(ValueError, "invalid target"):
                runner.validate_case({**self.cases[n], "effects": [effect], "order": []})
            with self.assertRaisesRegex(ValueError, "invalid target"):
                runner.check_effect(effect)

    def test_review_verification_reference(self):
        for n, skills, steps in [
            (10, "technical-documentation github-workflow git-workflow code-review", "repo review commit push"),
            (26, "technical-documentation code-review", "repo review"),
            (73, "github-workflow code-review", "review check-merge approval-bypass:demo/app#9 squash"),
            (74, "github-workflow code-review", "review check-merge"),
        ]:
            self.check(n, skills + " ref:implementation", steps)
            self.check(n, skills + " implementation", steps, False)
        self.check(75, "git-workflow github-workflow", "", False)

    def test_filtered_score_requires_reference_only_cases(self):
        # Generate one feasible timeline per definition to exercise CLI coverage.
        answers = []
        for n, case in runner.load_cases(skill="technical-documentation").items():
            pending = set(case["effects"] + case["required_steps"])
            for a, b in case["order"]:
                pending.update((a, b))
            steps = []
            while pending:
                blocked = {b for a, b in case["order"] if a in pending}
                step = min(pending - blocked)
                pending.remove(step)
                steps.append(step)
            skills = list(dict.fromkeys([case["first"][0], *case["required"]]))
            answers.append(dict(number=n, skills=skills, steps=steps))

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "plans.json"
            for items, expected in [(answers, 0), ([a for a in answers if a["number"] != 14], 1)]:
                path.write_text(json.dumps(items))
                result = subprocess.run([sys.executable, str(runner.HERE / "runner.py"), "score",
                                         str(path), "--skill", "technical-documentation"],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                if expected:
                    self.assertIn("Missing answers: [14]", result.stdout)

    def test_documentation_gate_when_review_is_optional(self):
        selected = runner.load_cases(skill="technical-documentation")
        for n in (32, 33, 36, 38, 39, 42, 43, 44, 46, 47, 56, 61):
            with self.subTest(number=n):
                skills = "github-workflow code-review ref:technical-documentation"
                if n in (32, 33):
                    skills = "git-workflow " + skills
                self.check(n, skills, "review check-merge")
                self.assertIn(n, selected)

    def test_title_and_merge_references(self):
        for n, steps in [(34, "title"), (51, ""), (43, ""), (44, ""), (46, ""), (47, ""), (61, "")]:
            self.check(n, "github-workflow ref:git-workflow", steps)
            self.check(n, "github-workflow git-workflow", steps, False)
        self.check(48, "github-workflow code-review ref:git-workflow",
                   "review draft self-assign check-ci ready")

    def test_existing_draft_gates(self):
        for n, suffix in [(53, ""), (57, " ready")]:
            skills = "github-workflow code-review"
            self.check(n, skills, "review check-merge" + suffix)
            self.check(n, skills, "check-merge" + suffix, False)
            self.check(n, skills, "check-merge" + suffix + " review", False)
            self.check(n, "github-workflow", "review check-merge" + suffix, False)

    def test_milestone_allowlist(self):
        self.check(6, "github-workflow", "check-ci")
        for steps in ("", "review", "check-ci review", "check-ci investigate", "check-ci rerun"):
            self.check(6, "github-workflow", steps, False)
        self.check(7, "code-review", "review")
        self.check(7, "code-review", "", False)
        self.check(19, "github-workflow code-review", "review check-ci check-merge")
        self.check(19, "github-workflow code-review", "review check-merge")
        self.check(47, "github-workflow", "review check-merge", False)
        self.check(47, "github-workflow code-review", "check-merge", False)
        self.check(47, "github-workflow", "check-merge")
        self.check(47, "github-workflow code-review", "review check-merge")

    def test_milestone_definitions(self):
        for required, optional in [(["review"], ["review"]), (["review"], ["unknown"]),
                                   (["review"], ["push"]), ([], ["review"]),
                                   (["review", "review"], [])]:
            with self.subTest(required=required, optional=optional), self.assertRaises(ValueError):
                runner.validate_case({**self.cases[19], "order": [], "required_steps": required,
                                      "optional_steps": optional})

    def test_all_milestone_boundaries(self):
        for n, case in self.cases.items():
            skills = list(dict.fromkeys([case["first"][0], *case["required"]]))
            for step in runner.MILESTONES - set(case["required_steps"] + case["optional_steps"]):
                with self.subTest(number=n, step=step), self.assertRaisesRegex(ValueError, "Unexpected milestones"):
                    runner.check_plan(case, dict(number=n, skills=skills, steps=[step]))

    def test_direct_plan_requires_matching_integer_number(self):
        for n, wrong in [(6, 999), (6, 7), (6, "6"), (6, 6.0), (1, True)]:
            case = self.cases[n]
            answer = dict(number=wrong, skills=case["first"], steps=case["required_steps"])
            with self.subTest(number=wrong), self.assertRaisesRegex(ValueError, "answer number"):
                runner.check_plan(case, answer)
