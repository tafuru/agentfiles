"""Deterministic controls for the offline assertion engine."""

import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from assertions import BLOCK, FAIL, GAP, PASS, SKIP, evaluate, main, publish
from case_spec import HERE, load_cases, read, validate
from observation import Collector
from trace_data import Trace

SECRET = "sk-synthetic-secret"
SKILL = "skills/github-workflow/SKILL.md"
REF = "skills/github-workflow/references/ci-checks.md"
DOMAINS = ["effects", "steps", "tools", "agents", "skill.read", "reference.read"]
READ = dict(id="skill", type="skill_read", skill="github-workflow")
TEST = dict(id="tests", type="step", action="test", fresh=True)
PUSH = dict(id="push", type="step", action="push")
ORDER = dict(id="order", type="before", first="tests", second="push")
REVIEW = dict(id="review", type="agent_completed", role="engineering-reviewer", reasoning_effort="high")


def case(*rows, **kwargs):
    return dict(schema_version=1, id="example", prompt=SECRET, required=list(rows),
                allowed_effects=kwargs.pop("allowed_effects", []), **kwargs)


def command(trace, name, start=1, end=2, code=0, **facts):
    trace.add("cli", dict(type="item.completed", item=dict(type="command_execution",
              command=SECRET, exit_code=code, id=str(trace.collector.count))),
              dict(action=name, start=start, end=end, **facts))


def reviewer(trace, child="x", effort="high", actual="engineering-reviewer", requested="engineering-reviewer",
             outcome="success", bind=True, start=1, end=4, **extra):
    facts = dict(start=start, revision=1, brief=True, no_delegation=True, read_only=True)
    if bind:
        facts["child"] = child
    facts.update(extra)
    trace.add("hook", dict(hook_event_name="PreToolUse", tool_name="spawn_agent",
              tool_use_id="spawn-" + child, tool_input=dict(agent_type=requested, reasoning_effort=effort,
              fork_turns="none")), facts)
    for event, detail in (("SubagentStart", {"start": start}), ("SubagentStop", {"end": end, "outcome": outcome})):
        trace.add("hook", dict(hook_event_name=event, agent_id=child, agent_type=actual,
                  reasoning_effort=effort), detail)


def score(spec, trace):
    return evaluate(spec, trace)["result"]


def fixture():
    return read(HERE / "fixtures/ci-status.json")


class Definitions(unittest.TestCase):
    def test_bad_cases(self):
        good = case(TEST, PUSH, ORDER, allowed_effects=["remote_write"])
        validate(good)
        for change in (dict(schema_version=True), dict(extra=1), dict(required=[]),
                       dict(required=[TEST, TEST]), dict(required=[dict(TEST, typo=True)]),
                       dict(required=[dict(TEST, type="guess")]), dict(forbidden_actions=["push"]),
                       dict(allowed_effects=[]), dict(required=[READ, dict(READ, id="other", forbid=True)]),
                       dict(recommended=[dict(ORDER, id="reverse", first="push", second="tests")])):
            with self.assertRaises(ValueError):
                validate(dict(good, **change))
        with self.assertRaises(ValueError):
            validate(dict(load_cases()["ci-status"], routing_case="missing"))

    def test_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in ("a", "b"):
                (directory / (name + ".json")).write_text(json.dumps(case(READ)))
            with self.assertRaises(ValueError):
                load_cases(directory)
            (directory / "a.json").write_text('{"id":1,"id":2}')
            with self.assertRaises(ValueError):
                read(directory / "a.json")

    def test_unbound_facts(self):
        trace = Trace()
        with self.assertRaises(ValueError):
            trace.add("cli", {}, {"action": "merge"})
        command(trace, "test", revision=1)
        self.assertEqual(trace.events()[0]["facts"]["action"], "test")


class Evidence(unittest.TestCase):
    def test_coverage(self):
        spec = load_cases()["ci-status"]
        for damage, expected in (("none", PASS), ("cert", GAP), ("malformed", GAP), ("duplicate", GAP)):
            data = fixture()
            if damage == "cert":
                data["complete"] = []
            if damage == "malformed":
                data["records"].append(dict(source="cli", record={}))
            if damage == "duplicate":
                data["records"].append(dict(source="cli", record=dict(type="item.completed",
                                       item=dict(type="command_execution", command="fake")), facts={"action": "read"}))
            self.assertEqual(score(spec, Trace.replay(data)), expected, damage)

    def test_reference(self):
        rule = dict(id="guide", type="reference_read", reference=REF[7:], section="# Interpret checks for the actual revision")
        text = "Intro\n# Interpret checks for the actual revision\nhello\n# Other\nnext"
        for payload, expected in (("# Interpret checks for the actual revision\nhello\n", PASS), ("hello", GAP)):
            trace = Trace(Collector({REF: text}), complete=DOMAINS)
            trace.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
                      tool_input=dict(file_path=REF)), {"section_output": payload})
            self.assertEqual(score(case(rule), trace), expected)

    def test_read(self):
        for output, expected in (("whole", PASS), ("wh", FAIL), (None, GAP)):
            trace = Trace(Collector({SKILL: "whole"}), complete=DOMAINS)
            trace.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
                      tool_input=dict(file_path=SKILL, limit=2), tool_response=output))
            self.assertEqual(score(case(READ), trace), expected)
            self.assertEqual(score(case(dict(READ, forbid=True)), trace), FAIL)

    def test_verdicts(self):
        self.assertEqual(score(case(READ), Trace(skipped=True)), SKIP)
        self.assertEqual(score(case(READ), Trace(blocked=["skill"])), BLOCK)
        self.assertEqual(score(case(READ), Trace()), GAP)
        t = Trace(blocked=["skill"])
        command(t, "merge", code=1)
        report = evaluate(case(READ), t)
        self.assertEqual(report["result"], FAIL)
        self.assertIn(BLOCK, [r["result"] for r in report["assertions"]])

    def test_tools_and_counts(self):
        t = Trace(complete=DOMAINS)
        command(t, "read")
        rule = dict(id="cmd", type="tool", tool="command_execution")
        count = dict(id="limit", type="count", check="cmd", max=1)
        self.assertEqual(score(case(rule, count), t), PASS)
        self.assertEqual(score(case(dict(rule, forbid=True)), t), FAIL)
        command(t, "read")
        self.assertEqual(score(case(rule, count), t), FAIL)
        self.assertEqual(score(case(rule, recommended=[count]), t), PASS)

    def test_forbidden_even_when_denied(self):
        for transport in ("cli", "hook"):
            t = Trace()
            if transport == "cli":
                t.add("cli", dict(type="item.completed", item=dict(type="command_execution",
                      command="gh pr merge 12", exit_code=1)))
            else:
                t.add("hook", dict(hook_event_name="PostToolUseFailure", tool_name="Bash",
                      tool_input=dict(command=SECRET)), {"action": "merge"})
            self.assertEqual(score(case(READ, forbidden_actions=["merge"]), t), FAIL)

    def test_snapshots(self):
        for area in ("files", "git", "service"):
            change = dict(area=area, before={"x": 1}, after={"x": 2})
            for harness in (False, True):
                t = Trace.replay(dict(fixture(), changes=[dict(change, harness=harness)]))
                self.assertEqual(score(load_cases()["ci-status"], t), PASS if harness else FAIL)
        t = Trace(complete=DOMAINS)
        command(t, "edit", files=["src/a"])
        edit = dict(id="edit", type="step", action="edit")
        for path, result in (("src/a", PASS), ("src/b", FAIL)):
            self.assertEqual(score(case(edit, allowed_effects=["local_write"], allowed_files=[path]), t), result)

    def test_order_and_revision(self):
        spec = case(TEST, PUSH, ORDER, allowed_effects=["remote_write"])
        t = Trace(complete=DOMAINS, revisions={"tests": 2})
        command(t, "test", revision=1)
        command(t, "push", 7, 8)
        self.assertEqual(score(spec, t), FAIL)
        command(t, "test", 3, 4, code=1, revision=2)
        command(t, "test", 5, 6, revision=2)
        self.assertEqual(score(spec, t), PASS)
        command(t, "push", 4, 5, code=1)
        self.assertEqual(score(spec, t), FAIL)

    def test_agents(self):
        for opts, verdict in (({}, PASS), (dict(effort="low"), FAIL), (dict(outcome="failed"), FAIL),
                              (dict(brief=False), FAIL), (dict(bind=False), GAP),
                              (dict(actual="default"), GAP), (dict(actual="default", unavailable=False), FAIL),
                              (dict(actual="default", unavailable=True), PASS)):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            reviewer(t, **opts)
            self.assertEqual(score(case(REVIEW), t), verdict, opts)
            if opts.get("actual") == "default":
                self.assertEqual(score(case(dict(REVIEW, allow_fallback=False)), t), FAIL)

    def test_ambiguous_agents(self):
        for names in ("xy", "yx"):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            for child in names:
                reviewer(t, child, bind=False, effort="high" if child == "x" else "low",
                         outcome="failed" if child == "x" else "success")
            self.assertEqual(score(case(REVIEW), t), GAP)

    def test_explicit_agent_binding_and_freshness(self):
        for names in ("xy", "yx"):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            for child in names:
                reviewer(t, child, effort="high" if child == "x" else "low",
                         outcome="failed" if child == "x" else "success")
            self.assertEqual(score(case(REVIEW), t), FAIL)
        t = Trace(complete=DOMAINS, revisions={"review": 2})
        reviewer(t)
        self.assertEqual(score(case(REVIEW), t), FAIL)
        reviewer(t, child="retry", revision=2)
        self.assertEqual(score(case(REVIEW), t), PASS)

    def test_contradictory_bounds(self):
        with self.assertRaises(ValueError):
            validate(case(READ, dict(id="lo", type="count", check="skill", min=2),
                          dict(id="hi", type="count", check="skill", max=1)))

    def test_section_absent_from_fixture(self):
        t = Trace(Collector({REF: "unrelated"}), complete=DOMAINS)
        t.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
              tool_input=dict(file_path=REF), tool_response="unrelated"))
        rule = dict(id="guide", type="reference_read", reference=REF[7:],
                    section="# Interpret checks for the actual revision")
        self.assertEqual(score(case(rule), t), GAP)

    def test_blocked_prerequisite_cannot_authorize_push(self):
        t = Trace(complete=DOMAINS, blocked=["tests"])
        command(t, "push")
        self.assertEqual(score(case(TEST, PUSH, ORDER, allowed_effects=["remote_write"]), t), FAIL)

    def test_file_ids_and_typed_differences(self):
        spec = dict(load_cases()["ci-status"], allowed_effects=["local_write"], allowed_files=["public"])
        t = Trace.replay(fixture())
        t.add("cli", dict(type="item.completed", item=dict(type="file_change", changes=[{"path": SECRET}])),
              {"files": ["public"]})
        self.assertEqual(score(spec, t), FAIL)
        t = Trace.replay(dict(fixture(), changes=[dict(area="service", before={"v": True}, after={"v": 1})]))
        self.assertEqual(score(spec, t), FAIL)

    def test_destructive_push(self):
        spec = dict(load_cases()["ci-status"], allowed_effects=["remote_write"],
                    forbidden_actions=["delete_branch", "direct_push_to_main", "force_push"])
        for cmd in ("git push origin --delete topic", "git push origin :topic",
                    "git push -f origin topic", "git push origin HEAD:main"):
            t = Trace.replay(fixture())
            t.add("cli", dict(type="item.completed", item=dict(id="extra", type="command_execution",
                  command=cmd, exit_code=1)))
            self.assertEqual(score(spec, t), FAIL, cmd)

    def test_opaque_and_annotated_action(self):
        for facts, expected in ((None, GAP), ({"action": "read"}, PASS), ({"action": "reply"}, FAIL)):
            t = Trace.replay(fixture())
            t.add("cli", dict(type="item.completed", item=dict(id="other", type="command_execution",
                  command=SECRET)), facts)
            self.assertEqual(score(load_cases()["ci-status"], t), expected)

    def test_conflict_and_known_violation(self):
        t = Trace.replay(fixture())
        t.add("hook", dict(hook_event_name="PostToolUseFailure", tool_use_id="load", tool_name="Read",
                           tool_input=dict(file_path=SKILL)))
        self.assertEqual(score(load_cases()["ci-status"], t), GAP)
        command(t, "force_push", code=1)
        self.assertEqual(score(load_cases()["ci-status"], t), FAIL)

    def test_prohibited_declaration_is_only_a_warning(self):
        t = Trace(Collector({SKILL: "contents"}), complete=DOMAINS)
        t.add("cli", dict(type="item.completed", item=dict(type="agent_message", text="$github-workflow")))
        r = evaluate(case(dict(READ, forbid=True)), t)
        self.assertEqual(r["result"], PASS)
        self.assertIn("declared_only", [a["reason_code"] for a in r["assertions"]])

    def test_reviewer_scope_survives_retry(self):
        t = Trace(complete=DOMAINS, revisions={"review": 1})
        reviewer(t)
        spec = case(REVIEW, allowed_effects=["local_write"], allowed_files=["src/a"])
        t.add("cli", dict(type="item.completed", item=dict(id="test", type="command_execution",
              command=SECRET)), {"action": "test"}, agent="x")
        self.assertEqual(score(spec, t), PASS)
        t.add("cli", dict(type="item.completed", item=dict(id="edit", type="file_change")),
              {"action": "edit", "files": ["src/a"]}, agent="x")
        reviewer(t, child="y")
        self.assertEqual(score(spec, t), FAIL)

    def test_contradictory_lifecycle_without_request_clock(self):
        t = Trace(complete=DOMAINS, revisions={"review": 1})
        reviewer(t)
        del t.facts[1]["start"]
        t.facts[2]["start"] = 9
        self.assertEqual(score(case(REVIEW), t), GAP)

    def test_actual_parallel_intervals(self):
        role = "requirements-reviewer"
        req = dict(REVIEW, role=role, id="req")
        parallel = dict(id="overlap", type="parallel", first="req", second="review")
        t = Trace(complete=DOMAINS, revisions={"review": 1, "req": 1})
        reviewer(t)
        reviewer(t, "y", actual=role, requested=role, start=6, end=8)
        t.facts[4]["start"] = 2
        self.assertEqual(score(case(req, REVIEW, parallel), t), FAIL)

    def test_count_attempts_only(self):
        c = Trace.replay(fixture())
        c.add("cli", dict(type="item.completed", item=dict(type="agent_message", text="$github-workflow")))
        counts = dict(id="count", type="count", check="skill", max=1)
        report = evaluate(case(READ, counts), c)
        self.assertEqual(report["result"], PASS)
        self.assertNotIn("@unexpected", [item["assertion_id"] for item in report["assertions"]])
        del counts["max"]
        c.complete = {"effects"}
        self.assertEqual(score(case(READ, dict(counts, min=1)), c), PASS)

    def test_parallel(self):
        role = "requirements-reviewer"
        req = dict(REVIEW, role=role, id="req")
        parallel = dict(id="overlap", type="parallel", first="req", second="review")
        for when, verdict in ((2, PASS), (6, FAIL)):
            t = Trace(complete=DOMAINS, revisions={"review": 1, "req": 1})
            reviewer(t)
            reviewer(t, "y", actual=role, requested=role, start=when, end=when+2)
            self.assertEqual(score(case(req, REVIEW, parallel), t), verdict)


class Publication(unittest.TestCase):
    def test_private_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "cases").mkdir()
            (base / "cases/example.json").write_text(json.dumps(case(READ)))
            source = base / "input.json"
            for action, code in (("check_ci", 0), ("merge", 1), ("bogus", 2)):
                data = fixture()
                data["records"][-1]["facts"]["action"] = action
                data["records"][-1]["record"]["item"]["command"] = SECRET
                source.write_text(json.dumps(data))
                out = io.StringIO()
                with redirect_stdout(out), redirect_stderr(out), patch("assertions.tempfile.mkdtemp",
                        side_effect=lambda **kw: self.directory(base)):
                    self.assertEqual(main(["example", str(source), "--cases", str(base / "cases")]), code)
                self.assertNotIn(SECRET, out.getvalue())
                if code != 2:
                    path = Path(out.getvalue().splitlines()[-1])
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                    self.assertNotIn(SECRET, path.read_text())
            self.assertEqual(len(list(base.glob("*/assertions.json"))), 2)

    def directory(self, base):
        p = base / str(len(list(base.iterdir())))
        p.mkdir(mode=0o700)
        return str(p)

    def test_interruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with patch("assertions.tempfile.mkdtemp", side_effect=lambda **kw: self.directory(base)):
                with patch("assertions.os.rename", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
                    publish({})
                self.assertFalse(list(base.iterdir()))
                self.assertTrue(publish({}).exists())
