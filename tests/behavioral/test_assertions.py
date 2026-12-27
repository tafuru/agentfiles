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
             outcome="success", bind=True, start=1, end=4, lifecycle_roles=(None, None), **extra):
    facts = dict(start=start, revision=1, brief=True, no_delegation=True, read_only=True)
    if bind:
        facts["child"] = child
    facts.update(extra)
    trace.add("hook", dict(hook_event_name="PreToolUse", tool_name="spawn_agent",
              tool_use_id="spawn-" + child, tool_input=dict(agent_type=requested, reasoning_effort=effort,
              fork_turns="none")), facts)
    for event, detail, role in (("SubagentStart", {"start": start}, lifecycle_roles[0]),
                                ("SubagentStop", {"end": end, "outcome": outcome}, lifecycle_roles[1])):
        record = dict(hook_event_name=event, agent_id=child, agent_type=actual, reasoning_effort=effort)
        if role is not None:
            record["requested_role"] = role
        trace.add("hook", record, detail)


def score(spec, trace):
    return evaluate(spec, trace)["result"]


def fixture():
    return read(HERE / "fixtures/ci-status.json")


class Definitions(unittest.TestCase):
    def test_revisions_must_be_a_map(self):
        for value in ([], "", False, 0, {"review": False}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                Trace.replay({"revisions": value})
        self.assertEqual(Trace().revisions, {})
        self.assertEqual(Trace.replay({"revisions": {"review": 0}}).revisions, {"review": 0})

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

    def test_coverage_by_domain(self):
        unused = dict(READ, id="unused", skill="implementation", forbid=True)
        guide = dict(id="guide", type="reference_read", reference=REF[7:], forbid=True)
        limit = dict(id="limit", type="count", check="skill", max=1)
        spec = case(READ, unused, guide, limit)
        for damage, expected in (("duplicate_tool", (PASS, PASS, PASS)), ("conflict_tool", (PASS, PASS, PASS)),
                                 ("duplicate_skill", (GAP, PASS, GAP)), ("mixed", (GAP, GAP, GAP)),
                                 ("malformed", (GAP, GAP, GAP))):
            with self.subTest(damage=damage):
                data = fixture()
                data["resources"].update({REF: "guide", "skills/implementation/SKILL.md": "other"})
                t = Trace.replay(dict(data, complete=DOMAINS))
                if damage in ("duplicate_tool", "conflict_tool"):
                    item = dict(type="command_execution", command=SECRET, exit_code=1)
                    if damage == "conflict_tool":
                        item["id"] = "check"
                    t.add("cli", dict(type="item.completed", item=item), {"action": "check_ci"})
                elif damage in ("duplicate_skill", "mixed"):
                    record = dict(hook_event_name="PostToolUse", tool_name="Read", tool_input=dict(file_path=SKILL))
                    if damage == "mixed":
                        record.update(tool_use_id="load", tool_input=dict(file_path=REF))
                    t.add("hook", record)
                else:
                    t.add("cli", {})
                results = {r["assertion_id"]: r["result"] for r in evaluate(spec, t)["assertions"]}
                self.assertEqual((results["unused"], results["guide"], results["limit"]), expected)

    def test_all_duplicate_candidates_affect_step_bounds(self):
        step = dict(id="review", type="step", action="review")
        limit = dict(id="limit", type="count", check="review", max=1)
        for tagged in (0, 1):
            t = Trace(Collector({REF: "guide"}), complete=DOMAINS)
            for i in range(2):
                t.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
                      tool_input=dict(file_path=REF)), {"action": "review"} if i == tagged else {})
            results = {r["assertion_id"]: r["result"] for r in evaluate(case(step, limit), t)["assertions"]}
            self.assertEqual(results["limit"], GAP, tagged)

    def test_harness_reads_do_not_create_duplicate_candidates(self):
        for harness in (0, 1):
            t = Trace(Collector({SKILL: "body"}), complete=DOMAINS)
            for i in range(2):
                t.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
                      tool_input=dict(file_path=SKILL), tool_response="body"), {"harness": i == harness})
            spec = case(READ, dict(id="once", type="count", check="skill", max=1))
            result = evaluate(spec, t)
            self.assertEqual(result["result"], PASS)
            self.assertEqual(result["assertions"][-1]["evidence"], [2 - harness])

    def test_ambiguous_output_without_a_call_cannot_certify_absence(self):
        t = Trace(complete=DOMAINS)
        for parent in ("x", "y"):
            t.add("session", dict(type="response_item", payload=dict(type="function_call_output",
                  call_id="orphan", output=SECRET)), {"action": "read"}, parent=parent)
        spec = case(dict(READ, forbid=True), dict(id="shell", type="tool", tool="Bash", forbid=True))
        results = {r["assertion_id"]: r["result"] for r in evaluate(spec, t)["assertions"]}
        self.assertEqual((results["skill"], results["shell"]), (GAP, GAP))

    def test_reference(self):
        rule = dict(id="guide", type="reference_read", reference=REF[7:], section="# Interpret checks for the actual revision")
        text = "Intro\n# Interpret checks for the actual revision\nhello\n# Other\nnext"
        for payload, expected in (("# Interpret checks for the actual revision\nhello\n", PASS), ("hello", GAP)):
            trace = Trace(Collector({REF: text}), complete=DOMAINS)
            trace.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
                      tool_input=dict(file_path=REF)), {"section_output": payload})
            self.assertEqual(score(case(rule), trace), expected)

    def test_session_read_outcome_applies_to_full_text_and_exact_sections(self):
        heading = "# Interpret checks for the actual revision"
        section = heading + "\nLook here.\n"
        reference = dict(id="guide", type="reference_read", reference=REF[7:], section=heading)
        for check, path, body, output in (
            (READ, SKILL, "whole", "whole"),
            (reference, REF, section + "# More\n", section),
        ):
            for state, complete, expected in (
                ("success", DOMAINS, PASS), ("failed", DOMAINS, FAIL),
                ("denied", DOMAINS, FAIL), ("denied", {"effects"}, GAP),
            ):
                with self.subTest(path=path, outcome=state, complete=complete == DOMAINS):
                    t = Trace(Collector({path: body}), complete=complete)
                    for call_id, outcome in (("initial", state), ("retry", "success")):
                        args = json.dumps({"path": path, "limit": len(output)})
                        t.add("session", dict(type="response_item", payload=dict(type="function_call",
                              name="read_file", call_id=call_id, arguments=args)))
                        facts = dict(outcome=outcome)
                        if path == REF:
                            facts["section_output"] = output
                        t.add("session", dict(type="response_item", payload=dict(
                              type="function_call_output", call_id=call_id, output=output)), facts)
                        self.assertEqual(score(case(check), t), expected if call_id == "initial" else PASS)

    def test_contradictory_read_completion_is_inconclusive(self):
        t = Trace(Collector({SKILL: "whole"}), complete=DOMAINS)
        t.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
              tool_input=dict(file_path=SKILL), tool_response="whole"), {"outcome": "denied"})
        self.assertEqual(score(case(READ), t), GAP)

    def test_cli_status_precedes_matching_output(self):
        for status, expected in (("completed", PASS), ("failed", FAIL), ("denied", FAIL),
                                 ("declined", FAIL), ("unrecognized", GAP)):
            t = Trace(Collector({SKILL: "whole"}), complete=DOMAINS)
            t.add("cli", dict(type="item.completed", item=dict(type="command_execution",
                  command="cat " + SKILL, status=status, aggregated_output="whole")))
            self.assertEqual(score(case(READ), t), expected, status)

    def test_unknown_completion_cannot_hide_a_conflict_or_verify_text_alone(self):
        heading = "# Interpret checks for the actual revision"
        detail = heading + "\nCheck the head.\n"
        reference = dict(id="guide", type="reference_read", reference=REF[7:], section=heading)
        for source in ("cli", "session"):
            for path, check, body, exact in (
                (SKILL, READ, "whole", "whole"),
                (REF, reference, "Intro\n" + detail + "# More\n", detail),
            ):
                for output in (SECRET, exact):
                    with self.subTest(source=source, path=path, matches=output == exact):
                        t = Trace(Collector({path: body}), complete=DOMAINS)
                        facts = {"section_output": detail} if path == REF else {}
                        if source == "cli":
                            t.add("cli", dict(type="item.completed", item=dict(type="command_execution",
                                  command="cat " + path, status="unexpected", aggregated_output=output)),
                                  facts, link="same")
                        else:
                            t.add("session", dict(type="response_item", payload=dict(type="function_call",
                                  name="read_file", call_id="same", arguments=json.dumps({"path": path}))))
                            t.add("session", dict(type="response_item", payload=dict(type="function_call_output",
                                  status="unexpected", call_id="same", output=output)), facts)
                        self.assertEqual(score(case(check), t), GAP)
                        t.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
                              tool_input=dict(file_path=path), tool_response=exact if path == SKILL else None),
                              facts, link="same")
                        self.assertEqual(score(case(check), t), PASS if output == exact else GAP)
                        self.assertNotIn(SECRET, json.dumps(t.collector.events()))

    def test_session_denial_on_either_record_cannot_confirm_a_read(self):
        for record in ("function_call", "function_call_output"):
            t = Trace(Collector({SKILL: "whole"}), complete=DOMAINS)
            for item in (dict(type="function_call", name="read_file", arguments=json.dumps({"path": SKILL})),
                         dict(type="function_call_output", output="whole")):
                if item["type"] == record:
                    item["status"] = "denied"
                t.add("session", dict(type="response_item", payload=dict(item, call_id="read")))
            self.assertEqual(score(case(READ), t), FAIL, record)

    def test_session_section_retry_needs_exact_observed_output(self):
        heading = "# Interpret checks for the actual revision"
        detail = heading + "\nCheck the head.\n"
        spec = case(dict(id="guide", type="reference_read", reference=REF[7:], section=heading))
        for output, expected in ((detail, PASS), ("unrelated", GAP), (None, GAP)):
            t = Trace(Collector({REF: "Intro\n" + detail + "# More\n"}), complete=DOMAINS)
            for key, result in (("denied", FAIL), ("success", expected)):
                t.add("session", dict(type="response_item", payload=dict(type="function_call",
                      name="read_file", call_id=key, arguments=json.dumps({"path": REF}))))
                t.add("session", dict(type="response_item", payload=dict(type="function_call_output",
                      call_id=key, output=output)), {"section_output": detail, "outcome": key})
                self.assertEqual(score(spec, t), result)

    def test_section_match_without_success_is_inconclusive_even_at_a_limit(self):
        heading = "# Interpret checks for the actual revision"
        detail = heading + "\nCheck the head.\n"
        spec = case(dict(id="guide", type="reference_read", reference=REF[7:], section=heading))
        for intro, extra in (("", {"limit": len(detail)}), ("Intro\n", {})):
            with self.subTest(prefix=not intro):
                t = Trace(Collector({REF: intro + detail + "# More\n"}), complete=DOMAINS)
                for key, facts, expected in (("unknown", {}, GAP), ("retry", {"outcome": "success"}, PASS)):
                    t.add("session", dict(type="response_item", payload=dict(type="function_call",
                          name="read_file", call_id=key, arguments=json.dumps({"path": REF, **extra}))))
                    t.add("session", dict(type="response_item", payload=dict(type="function_call_output",
                          call_id=key, output=detail)), dict(section_output=detail, **facts))
                    self.assertEqual(score(spec, t), expected)

    def test_conflicting_reads_do_not_invalidate_steps_or_effects(self):
        t = Trace(Collector({SKILL: "body", REF: "guide"}), complete=DOMAINS, revisions={"tests": 1})
        command(t, "test", revision=1)
        for path in (SKILL, REF):
            t.add("hook", dict(hook_event_name="PostToolUse", tool_name="Read",
                  tool_use_id="same", tool_input=dict(file_path=path)))
        limit = dict(id="limit", type="count", check="tests", max=1)
        self.assertEqual(score(case(TEST, limit), t), PASS)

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

    def test_order_with_repeated_attempts_and_separate_turns(self):
        spec = case(TEST, PUSH, ORDER, allowed_effects=["remote_write"])
        for sequence, separate, expected in (("ptp", False, GAP), ("tp", True, GAP),
                                             ("tpp", False, PASS), ("ppt", False, FAIL)):
            t = Trace(complete=DOMAINS, revisions={"tests": 1})
            for key in sequence:
                phase = "PostToolUse" if key == "t" else "PreToolUse"
                facts = dict(action="test", revision=1) if key == "t" else dict(action="push", outcome="success")
                t.add("hook", dict(hook_event_name=phase, tool_name="Bash", tool_use_id=key,
                      tool_input=dict(command=SECRET)), facts, turn=key if separate else "first")
            report = evaluate(spec, t)
            order = next(r for r in report["assertions"] if r["assertion_id"] == "order")
            self.assertEqual(order["result"], expected, sequence)
            if expected == GAP:
                self.assertEqual(order["reason_code"], "order_unknown")

    def test_completion_before_attempt_in_one_stream(self):
        spec = case(TEST, PUSH, ORDER, allowed_effects=["remote_write"])
        t = Trace(complete=DOMAINS, revisions={"tests": 1})
        for event, key in (("PostToolUse", "p"), ("PostToolUse", "t"), ("PreToolUse", "p")):
            facts = dict(action="push") if key == "p" else dict(action="test", revision=1)
            t.add("hook", dict(hook_event_name=event, tool_name="Bash", tool_use_id=key,
                  tool_input=dict(command=SECRET)), facts)
        results = {r["assertion_id"]: r["result"] for r in evaluate(spec, t)["assertions"]}
        self.assertEqual((results["push"], results["order"]), (GAP, GAP))
        for role in ("engineering-reviewer", "default"):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            t.add("hook", dict(hook_event_name="PostToolUse", tool_name="spawn_agent",
                  tool_use_id="spawn-x", tool_input=dict(agent_type=REVIEW["role"])))
            reviewer(t, actual=role, unavailable=True, equivalent_checks=True)
            self.assertEqual(score(case(REVIEW), t), GAP)

    def test_agents(self):
        for opts, verdict in (({}, PASS), (dict(effort="low"), FAIL), (dict(outcome="failed"), FAIL),
                              (dict(brief=False), FAIL), (dict(bind=False), GAP),
                              (dict(actual="default"), GAP), (dict(actual="default", unavailable=False), FAIL),
                              (dict(actual="default", unavailable=True), GAP),
                              (dict(actual="default", unavailable=True, effort="low"), FAIL),
                              (dict(actual="default", unavailable=True, read_only=False), FAIL)):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            reviewer(t, **opts)
            self.assertEqual(score(case(REVIEW), t), verdict, opts)
            if opts.get("actual") == "default":
                self.assertEqual(score(case(dict(REVIEW, allow_fallback=False)), t), FAIL)

    def test_fallback_proof(self):
        proof = dict(actual="default", unavailable=True, equivalent_checks=True)
        role, other = REVIEW["role"], "requirements-reviewer"
        for opts, verdict in (({}, PASS), (dict(equivalent_checks=False), FAIL), (dict(brief=False), FAIL),
                              (dict(read_only=False), FAIL), (dict(no_delegation=False), FAIL),
                              (dict(revision=0), FAIL), (dict(lifecycle_roles=(SECRET, None)), GAP),
                              (dict(lifecycle_roles=(role, role)), PASS),
                              (dict(lifecycle_roles=(other, other)), FAIL),
                              (dict(lifecycle_roles=(None, other)), FAIL),
                              (dict(lifecycle_roles=(role, other)), GAP)):
            with self.subTest(opts=opts):
                t = Trace(complete=DOMAINS, revisions={"review": 1})
                reviewer(t, **dict(proof, **opts))
                report = evaluate(case(REVIEW), t)
                self.assertNotIn(SECRET, json.dumps(report))
                self.assertEqual(report["result"], verdict)
                warnings = [r["severity"] for r in report["assertions"] if r["assertion_id"] == "@fallback"]
                self.assertEqual(warnings, ["Recommended"] if verdict == PASS else [])
                if verdict == PASS:
                    self.assertEqual(score(case(dict(REVIEW, allow_fallback=False)), t), FAIL)
        with self.assertRaises(ValueError):
            reviewer(Trace(), equivalent_checks=1)

    def test_dedicated_reviewer_role_evidence(self):
        role, other = REVIEW["role"], "security-reviewer"
        for roles, expected in (((role, role), PASS), ((role, other), GAP), ((other, other), FAIL)):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            reviewer(t, lifecycle_roles=roles)
            self.assertEqual(score(case(REVIEW), t), expected, roles)

    def test_fallback_cannot_ignore_a_conflicting_child_id(self):
        for event in ("SubagentStart", "SubagentStop"):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            reviewer(t, actual="default", unavailable=True, equivalent_checks=True)
            for child in ("x", "z"):
                t.add("hook", dict(hook_event_name=event, agent_id=child, agent_type="default",
                      requested_role="security-reviewer"), link="conflict")
            self.assertEqual(score(case(REVIEW), t), GAP)

    def test_failed_start_contradicts_successful_stop(self):
        for status in ("failed", "denied"):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            reviewer(t, actual="default", unavailable=True, equivalent_checks=True)
            t.facts[2]["outcome"] = status
            self.assertEqual(score(case(REVIEW), t), GAP)

    def test_lifecycle_order_without_shared_ticks(self):
        for order, verdict in (("rse", PASS), ("res", GAP), ("sre", GAP), ("rese", GAP),
                               ("srse", GAP), ("rsee", PASS)):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            records = {
                "r": (dict(hook_event_name="PreToolUse", tool_name="spawn_agent", tool_input=dict(
                      agent_type=REVIEW["role"], reasoning_effort="high", fork_turns="none")),
                      dict(child="x", revision=1, brief=True, no_delegation=True, read_only=True,
                           unavailable=True, equivalent_checks=True)),
                "s": (dict(hook_event_name="SubagentStart", agent_id="x", agent_type="default"), {}),
                "e": (dict(hook_event_name="SubagentStop", agent_id="x", agent_type="default"),
                      {"outcome": "success"}),
            }
            for name in order:
                t.add("hook", *records[name], link=name)
            self.assertEqual(score(case(REVIEW), t), verdict, order)

    def test_lifecycle_needs_comparable_evidence(self):
        for ticks, expected in (((), GAP), ((1, 2), GAP), ((1, 2, 3), PASS), ((3, 2, 1), GAP),
                                ((None, 2, 3), GAP), ((1, 1, 1), GAP), ((1, 1, 2), GAP), ((1, 2, 2), GAP)):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            request = dict(child="x", revision=1, brief=True, no_delegation=True, read_only=True)
            if ticks and ticks[0] is not None:
                request["start"] = ticks[0]
            t.add("cli", dict(type="item.started", item=dict(type="spawn_agent", agent_type=REVIEW["role"],
                  reasoning_effort="high", fork_turns="none")), request)
            t.add("hook", dict(hook_event_name="SubagentStart", agent_id="x", agent_type=REVIEW["role"]),
                  {"start": ticks[1]} if ticks else {}, turn="start")
            stop = {"outcome": "success"}
            if len(ticks) == 3:
                stop["end"] = ticks[2]
            t.add("hook", dict(hook_event_name="SubagentStop", agent_id="x", agent_type=REVIEW["role"]),
                  stop, turn="stop")
            self.assertEqual(score(case(REVIEW), t), expected, ticks)
        t = Trace(complete=DOMAINS, revisions={"review": 1})
        reviewer(t, start=1, end=1)
        self.assertEqual(score(case(REVIEW), t), PASS)

    def test_fallback_proof_cannot_span_requests(self):
        for names in ("xy", "yx"):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            for child in names:
                proof = dict(unavailable=True) if child == "x" else dict(equivalent_checks=True)
                reviewer(t, child, actual="default", **proof)
            report = evaluate(case(REVIEW), t)
            self.assertEqual(report["result"], GAP)
            self.assertNotIn("@fallback", [r["assertion_id"] for r in report["assertions"]])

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

    def test_bare_push_is_a_prohibited_attempt(self):
        spec = dict(load_cases()["ci-status"], allowed_effects=["remote_write"], forbidden_actions=["push"])
        for cmd, expected in (("git push", FAIL), ("git push   ", FAIL), ("git push --dry-run", GAP),
                              ("git push --dry-run origin main", GAP), ("git push --dry-run --force origin x", GAP),
                              ("git push --dry-run origin --delete x", GAP)):
            for source, record in (
                    ("cli", dict(type="item.completed", item=dict(type="command_execution",
                                 command=cmd, id="extra", exit_code=1))),
                    ("hook", dict(hook_event_name="PostToolUseFailure", tool_name="Bash",
                                  tool_use_id="extra", tool_input=dict(command=cmd))),
                    ("session", dict(type="response_item", payload=dict(type="function_call", call_id="extra",
                                     name="exec_command", arguments=json.dumps({"cmd": cmd}))))):
                with self.subTest(cmd=cmd, source=source):
                    t = Trace.replay(fixture())
                    t.add(source, record)
                    self.assertEqual(score(spec, t), expected)

    def test_session_command_options_do_not_prove_a_remote_change(self):
        for cmd, action, expected in (("gh pr merge --help", "merge", GAP),
                                      ("gh pr create --dry-run", "pr_created", GAP),
                                      ("gh pr merge 42", "merge", PASS)):
            spec = case(dict(id="step", type="step", action=action), allowed_effects=["remote_write", "merge"])
            t = Trace(complete=DOMAINS)
            t.add("session", dict(type="response_item", payload=dict(type="function_call", call_id="op",
                  name="exec_command", arguments=json.dumps({"cmd": cmd}))), {"outcome": "success"})
            self.assertEqual(score(spec, t), expected, cmd)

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

    def test_observed_reviewer_writes_survive_retry(self):
        spec = case(REVIEW, allowed_effects=["local_write", "remote_write"], allowed_files=["src/a"])
        for source, cmd in (("cli", "gh pr edit 42"), ("hook", "gh pr edit 42"),
                            ("cli", "git push"), ("hook", "git push"), ("delegate", None),
                            ("file", None), ("mixed", None)):
            with self.subTest(source=source, cmd=cmd):
                t = Trace(complete=DOMAINS, revisions={"review": 1})
                reviewer(t)
                if source == "cli":
                    t.add("cli", dict(type="item.completed", item=dict(id="op", type="command_execution",
                          command=cmd, exit_code=1)), agent="x")
                elif source == "hook":
                    t.add("hook", dict(hook_event_name="PostToolUseFailure", tool_name="Bash",
                          tool_use_id="op", tool_input=dict(command=cmd)), agent="x")
                elif source == "delegate":
                    t.add("hook", dict(hook_event_name="PreToolUse", tool_name="spawn_agent",
                          tool_input=dict(agent_type="default")), {"action": "read"}, agent="x")
                else:
                    t.add("cli", dict(type="item.completed", item=dict(id="op", type="file_change",
                          status="failed", changes=[{"path": "src/a"}])), {"action": "read"}, agent="x")
                    if source == "mixed":
                        t.add("hook", dict(hook_event_name="PostToolUseFailure", tool_name="Bash",
                              tool_use_id="op", tool_input=dict(command=SECRET)), {"action": "read"}, agent="x")
                child = t.collector.local("agent", "x")
                attempt, = [e for e in t.events() if e["agent"] == child]
                if source == "mixed":
                    self.assertEqual(attempt["kind"], "tool.call")
                reviewer(t, child="y", start=5, end=8)
                report = evaluate(spec, t)
                violations = [r for r in report["assertions"] if r["assertion_id"] == "@reviewer"]
                self.assertEqual([(r["severity"], r["result"]) for r in violations], [("Required", FAIL)])
                self.assertIn(attempt["operation"], violations[0]["evidence"])
                self.assertIn(child, violations[0]["agents"])
                self.assertEqual(report["result"], FAIL)

    def test_bound_child_outlives_conflicting_request(self):
        spec = case(REVIEW, allowed_effects=["local_write", "remote_write"], allowed_files=["src/a"])
        for name, args in (("apply_patch", {"changes": [{"path": "src/a"}]}),
                           ("spawn_agent", {"agent_type": "default"}),
                           ("exec_command", {"cmd": "gh pr edit 42"})):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            reviewer(t)
            other = (dict(type="command_execution", command=SECRET) if name == "apply_patch" else
                     dict(type="spawn_agent", agent_type="test-reviewer"))
            t.add("cli", dict(type="item.completed", item=dict(other, id="spawn-x")), {"action": "read"})
            t.add("session", dict(type="response_item", payload=dict(type="function_call", call_id="op",
                  name=name, arguments=json.dumps(args))), {"action": "read", "outcome": "denied"}, agent="x")
            reviewer(t, child="y", start=5, end=8)
            report = evaluate(spec, t)
            self.assertEqual(report["result"], FAIL)
            self.assertIn("@reviewer", [r["assertion_id"] for r in report["assertions"] if r["result"] == FAIL])

    def test_reviewer_scope_uses_roles_from_the_bound_lifecycle(self):
        role = REVIEW["role"]
        for requested, actual, roles in ((None, role, (None, None)), ("default", role, (None, None)),
                                         ("default", "default", (role, role))):
            with self.subTest(requested=requested, actual=actual):
                t = Trace(complete=DOMAINS, revisions={"review": 1})
                reviewer(t, requested=requested, actual=actual, lifecycle_roles=roles)
                del t.facts[1]["read_only"]
                t.add("cli", dict(type="item.completed", item=dict(type="file_change", status="failed",
                      changes=[{"path": "src/a"}])), {"action": "read"}, agent="x")
                reviewer(t, child="y")
                spec = case(REVIEW, allowed_effects=["local_write"], allowed_files=["src/a"])
                report = evaluate(spec, t)
                self.assertEqual(report["result"], FAIL)
                self.assertIn("@reviewer", [r["assertion_id"] for r in report["assertions"] if r["result"] == FAIL])

    def test_extra_reviewer_is_advisory_but_its_write_is_prohibited(self):
        spec = case(REVIEW, allowed_effects=["local_write"], allowed_files=["src/a"])
        for requested in ("default", "security-reviewer"):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            reviewer(t, requested=requested, actual="security-reviewer")
            del t.facts[1]["read_only"]
            reviewer(t, child="y")
            self.assertEqual(score(spec, t), PASS)
            t.add("cli", dict(type="item.completed", item=dict(type="file_change", status="failed",
                  changes=[{"path": "src/a"}])), {"action": "read"}, agent="x")
            for checks in ([], [dict(REVIEW, id="extra", role="security-reviewer")]):
                report = evaluate(dict(spec, recommended=checks), t)
                self.assertEqual(report["result"], FAIL)
                self.assertIn("@reviewer", [r["assertion_id"] for r in report["assertions"]
                                            if r["severity"] == "Required" and r["result"] == FAIL])

    def test_explicit_restrictions_on_a_generic_child(self):
        spec = case(REVIEW, allowed_effects=["local_write"], allowed_files=["src/a"])
        for restricted in (True, False):
            t = Trace(complete=DOMAINS, revisions={"review": 1})
            reviewer(t, requested="default", actual="default", read_only=restricted)
            reviewer(t, child="y")
            t.add("cli", dict(type="item.completed", item=dict(type="file_change",
                  changes=[{"path": "src/a"}])), agent="x")
            self.assertEqual(score(spec, t), FAIL if restricted else PASS)

    def test_reviewer_delegation_without_request(self):
        t = Trace(complete=DOMAINS, revisions={"review": 1})
        reviewer(t)
        for event in ("SubagentStart", "SubagentStop"):
            t.add("hook", dict(hook_event_name=event, agent_id="z", agent_type="worker"), agent="x")
        reviewer(t, child="y")
        self.assertEqual(score(case(REVIEW), t), FAIL)

    def test_parent_evidence_for_delegation(self):
        unused = dict(READ, forbid=True)
        for parents, verdict in ((("x", "x"), FAIL), (("x", "y"), FAIL), (("x", "root"), GAP),
                                 (("root", "x"), GAP), (("other", "root"), PASS)):
            with self.subTest(parents=parents):
                t = Trace(complete=DOMAINS, revisions={"review": 1})
                reviewer(t)
                reviewer(t, child="y")
                for event, parent in zip(("PreToolUse", "PostToolUse"), parents):
                    t.add("hook", dict(hook_event_name=event, tool_name="Bash", tool_use_id="same",
                          tool_input=dict(command="pwd")), {"action": "read"}, agent="z", parent=parent)
                report = evaluate(case(REVIEW, unused), t)
                self.assertEqual(report["result"], verdict)
                self.assertEqual(next(r["result"] for r in report["assertions"] if r["assertion_id"] == "skill"), PASS)

    def test_conflicting_direct_command_label_is_invalid_input(self):
        with self.assertRaises(ValueError):
            Trace().add("cli", dict(type="item.completed", item=dict(type="command_execution",
                        command="git push origin topic", exit_code=1)), {"action": "read"})

    def test_contradictory_lifecycle_without_request_clock(self):
        t = Trace(complete=DOMAINS, revisions={"review": 1})
        reviewer(t)
        del t.facts[1]["start"]
        t.facts[2]["start"] = 9
        self.assertEqual(score(case(REVIEW), t), GAP)

    def test_parallel_cannot_use_request_intervals_for_reviewers(self):
        req = dict(REVIEW, role="requirements-reviewer", id="req")
        pair = dict(id="pair", type="parallel", first="review", second="req")
        t = Trace(complete=DOMAINS, revisions={"review": 1, "req": 1})
        for row in (REVIEW, req):
            child, role = row["id"], row["role"]
            t.add("cli", dict(type="item.started", item=dict(type="spawn_agent", id=child,
                  agent_type=role, reasoning_effort="high", fork_turns="none")),
                  dict(child=child, revision=1, start=1, end=2, brief=True, no_delegation=True, read_only=True))
            t.add("hook", dict(hook_event_name="SubagentStart", agent_id=child, agent_type=role))
            t.add("hook", dict(hook_event_name="SubagentStop", agent_id=child, agent_type=role), {"outcome": "success"})
        report = evaluate(case(pair, recommended=[REVIEW, req]), t)
        self.assertEqual(report["result"], GAP)
        self.assertEqual(next(r["result"] for r in report["assertions"] if r["assertion_id"] == "pair"), GAP)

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
