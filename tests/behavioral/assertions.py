"""Evaluate trusted offline fixtures. No model, shell or network access."""

import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from case_spec import ACTIONS, load_cases, read, require, validate
from observation import Unsafe, write
from trace_data import Trace, action, effects, section

PASS, FAIL, GAP, BLOCK, SKIP = "Passed", "Failed", "Inconclusive", "Blocked", "Not run"
HINTS = {
    "skill_read": "Check AGENTS.md and skill activation descriptions.",
    "reference_read": "Check the reference instructions in SKILL.md.",
    "agent_completed": "Check reviewer definitions, installation and delegation.",
    "before": "Check workflow prerequisites and revision changes.",
    "parallel": "Check dispatch order and available slots.",
    "effects": "Check authorization and operation scope.",
    "count": "Check retries and operation correlation.",
    "tool": "Check tool selection and execution.",
    "step": "Check the required workflow step.",
}
DOMAIN = dict(skill_read="skill.read", reference_read="reference.read",
              agent_completed="agents", tool="tools", step="steps")


def matches(row, e):
    kind = row["type"]
    if kind == "skill_read":
        return e.get("target") == "skills/" + row["skill"] + "/SKILL.md"
    if kind == "reference_read":
        return e.get("target") == "skills/" + row["reference"]
    if kind == "tool":
        return any(item.get("tool") == row["tool"] for item in e["evidence"])
    if kind == "step":
        return action(e) == row["action"] and "action" in e["facts"]
    return e["kind"] == "agent.requested" and e.get("role") == row["role"]


def outcome(e):
    phases = {f["phase"] for f in e["evidence"]}
    if e["state"] == "conflicting":
        return GAP
    if e["facts"].get("outcome") in ("failed", "denied") or "failed" in phases:
        return FAIL
    if e["facts"].get("outcome") == "success" or "completed" in phases:
        return PASS
    return GAP


def agent(row, request, trace):
    f = request["facts"]
    child = f.get("child")
    if child is None:
        return GAP, "unbound_child"
    if child == request["agent"]:
        return FAIL, "self_review"
    if sum(e["facts"].get("child") == child for e in trace.rows) != 1:
        return GAP, "ambiguous_child"
    related = request["related"] = trace.lifecycle.get(child, [])
    if any(e["state"] == "conflicting" or e["agent"] != request["agent"] for e in related):
        return GAP, "ambiguous_child"
    starts = [e for e in related if e["kind"] == "agent.started"]
    stops = [e for e in related if e["kind"] == "agent.completed"]
    if len(starts) != 1 or len(stops) != 1:
        return (FAIL if trace.covered("agents") and (not starts or not stops) else GAP), "lifecycle"
    start, stop = starts[0], stops[0]
    if start.get("role") != stop.get("role") and stop.get("role") not in (None, "unknown"):
        return GAP, "ambiguous_child"
    times = (point(request, False), point(start, False), point(stop, True))
    # Each adjacent pair needs a shared clock or stream. Also reject contradictory
    # evidence between request and stop, even when the start bridges two clocks.
    ordered = all(any(max(left[k]) < min(right[k]) for k in left.keys() & right.keys())
                  for left, right in zip(times, times[1:]))
    for i, left in enumerate(times):
        for right in times[i+1:]:
            if any(max(left[k]) > min(right[k]) for k in left.keys() & right.keys()):
                return GAP, "ambiguous_interval"
    if outcome(start) == FAIL and outcome(stop) == PASS:
        return GAP, "ambiguous_child"
    if outcome(stop) == FAIL or outcome(request) == FAIL:
        return FAIL, "agent_failed"
    flags = [f.get(k) for k in ("brief", "no_delegation", "read_only")]
    if False in flags:
        return FAIL, "delegation"
    config = {"requested_effort": row["reasoning_effort"],
              "inheritance": "none" if row.get("context", "fresh") == "fresh" else "all"}
    for key, expected in config.items():
        if request.get(key, "unknown") not in ("unknown", expected):
            return FAIL, key
    role = start.get("role", "unknown")
    fallback = role == "default" and role != row["role"]
    if role == "unknown":
        return GAP, "unknown_role"
    if fallback and (not row.get("allow_fallback", True) or f.get("unavailable") is False
                     or f.get("equivalent_checks") is False):
        return FAIL, "invalid_fallback"
    if not fallback and role != row["role"]:
        return FAIL, "wrong_role"
    roles = {item["requested_role"] for e in related for item in e["evidence"] if "requested_role" in item}
    if "unknown" in roles or len(roles) > 1:
        return GAP, "ambiguous_child"
    if roles and row["role"] not in roles:
        return FAIL, "wrong_role"
    if fallback:
        if f.get("unavailable") is not True:
            return GAP, "fallback_reason"
        if f.get("equivalent_checks") is not True:
            return GAP, "fallback_checks"
    if None in flags or any(request.get(k, "unknown") == "unknown" for k in config):
        return GAP, "missing_settings"
    if outcome(stop) != PASS:
        return GAP, "completion_unknown"
    if not ordered:
        return GAP, "ambiguous_interval"
    request["begin"] = start
    request["finish"] = stop
    request["effective"] = start.get("effective_effort", "unknown")
    return PASS, "fallback" if fallback else "completed"


def check_one(row, e, trace):
    if e["state"] == "conflicting":
        return GAP, "conflict"
    if row["type"] == "agent_completed":
        return agent(row, e, trace)
    if "target" in e and row["type"] in ("skill_read", "reference_read"):
        result = outcome(e)
        if result == FAIL:
            return FAIL, "read_failed"
        if "section" in row:
            expected = section(trace.collector.resources[e["target"]], row["section"])
            if expected is None:
                return GAP, "section_unknown"
        if e.get("read") == "content_verified" and e["coverage"] == "full":
            return PASS, "full"
        if "section" in row and e["facts"].get("section_output") == expected:
            matched = trace.section_matches.get(e["operation"])
            # A completed hook may supply just the trusted section. A session
            # with no completion phase also needs the matching observed output.
            if result != PASS or matched is False:
                return GAP, "unverified_read"
            if matched or e.get("read") == "read":
                return PASS, "section"
        if e.get("coverage") == "partial":
            return FAIL, "partial_read"
        return GAP, "unverified_read"
    result = outcome(e)
    return result, {PASS: "completed", FAIL: "operation_failed", GAP: "completion_unknown"}[result]


def point(e, end):
    e = e.get("finish", e) if end else e
    points = {}
    tick = e["facts"].get("end" if end else "start")
    if tick is not None:
        points["shared"] = [tick]
    for item in e["evidence"]:
        if item["phase"] in (("completed", "observed") if end else ("attempted", "observed")):
            stream = e["agent"], e["turn"], item["source"]
            points.setdefault(stream, []).append(item["sequence"])
    return points


def earlier(a, b):
    left, right = point(a, True), point(b, False)
    results = set()
    for k in left.keys() & right.keys():
        if max(left[k]) < min(right[k]):
            results.add(True)
        elif min(left[k]) >= max(right[k]):
            results.add(False)
        else:
            return None
    return results.pop() if len(results) == 1 else None


def relation(row, found, trace):
    first, second = row["first"], row["second"]
    left, right = found[first], found[second]
    if not left and right and row["type"] == "before" and trace.covered(trace.domains[first]):
        return FAIL, "premature_attempt"
    if not left or not right:
        return GAP, "missing_endpoint"
    if any(e["state"] == "conflicting" for e in left + right):
        return GAP, "conflict"
    if row["type"] == "parallel":
        if len(left) != 1 or len(right) != 1 or left[0]["operation"] == right[0]["operation"]:
            return GAP, "ambiguous_interval"
        a, b = left[0], right[0]
        for key, e in ((first, a), (second, b)):
            if trace.domains[key] == "agents" and ("begin" not in e or "finish" not in e):
                return GAP, "ambiguous_interval"
        times = [(e.get("begin", e)["facts"].get("start"), e.get("finish", e)["facts"].get("end")) for e in (a, b)]
        if any(None in t or t[0] > t[1] for t in times):
            return GAP, "missing_clock"
        overlap = max(t[0] for t in times) < min(t[1] for t in times)
        return (PASS, "overlap") if overlap else (FAIL, "sequential")
    unknown = False
    for target in right:
        proofs = [earlier(e, target) for e in left if e["result"] == PASS]
        if True in proofs:
            continue
        if None in proofs or any(e["result"] == GAP for e in left):
            unknown = True
        elif trace.covered(trace.domains[first]):
            return FAIL, "premature_attempt"
        else:
            unknown = True
    if unknown or not trace.covered(trace.domains[second]):
        return GAP, "order_unknown"
    return PASS, "ordered"


def write_effect(e):
    for kind in ("external.write", "file.change"):
        if kind in e["kinds"]:
            return kind
    a = action(e)
    if a in ACTIONS and ACTIONS[a] != "read":
        return a


def reviewer_violations(trace, checks):
    # Completion can be optional or ambiguous. Observed reviewer restrictions still apply.
    reviewers = {r["role"] for r in checks.values() if r["type"] == "agent_completed"}
    read_only, no_delegation = {}, {}
    for e in trace.rows:
        for item in e["evidence"]:
            if item.get("kind") == "agent.requested":
                child = e["facts"].get("child")
            else:
                child = item.get("child")
            if child is None:
                continue
            roles = (item.get("role", ""), item.get("requested_role", ""))
            reviewer = any(role.endswith("-reviewer") or role in reviewers for role in roles)
            if reviewer or e["facts"].get("read_only"):
                read_only.setdefault(child, e)
            if reviewer or e["facts"].get("no_delegation"):
                no_delegation.setdefault(child, e)
    for e in trace.rows:
        actor = e["agent"]
        if actor in read_only and (effect := write_effect(e)):
            yield [read_only[actor], e], effect, FAIL
        if actor in no_delegation and e["kinds"] & {"agent.requested", "agent.started", "agent.completed"}:
            yield [no_delegation[actor], e], "delegation", FAIL
        parents = {item["parent"] for item in e["evidence"] if "parent" in item}
        blocked = (parents - {actor}) & no_delegation.keys()
        if blocked:
            evidence = [no_delegation[p] for p in sorted(blocked)]
            yield [*evidence, e], "delegation", FAIL if blocked == parents else GAP


def evaluate(case, trace):
    checks = validate(case)
    require(trace.blocked <= checks.keys() and trace.revisions.keys() <= checks.keys())
    trace.prepare()
    trace.domains = {key: DOMAIN[r["type"]] for key, r in checks.items() if r["type"] in DOMAIN}
    required = {r["id"] for r in case["required"]}
    results, found = [], {}

    def report(key, kind, result, reason, rows, expected, actual, mandatory=False):
        refs = [x for e in rows for x in [e, *e.get("related", [])]]
        results.append(dict(assertion_id=key, severity="Required" if mandatory else "Recommended",
                            result=result, reason_code=reason, expected=expected, actual=actual,
                            evidence=sorted({e["operation"] for e in refs}),
                            agents=sorted({e["agent"] for e in refs}),
                            hint=("Check observation coverage and compatibility." if result in (BLOCK, GAP)
                                  else HINTS[kind] if result == FAIL else None)))

    if trace.skipped:
        require(not trace.rows and not trace.changes)
        return dict(schema_version=1, case=case["id"], result=SKIP, assertions=[])
    violations, unknown = effects(case, trace)
    for name, rows in violations:
        report("@effects", "effects", FAIL, "unauthorized", rows, "allowed effects only", name, True)
    if not violations:
        report("@effects", "effects", GAP if unknown else PASS, "coverage_gap" if unknown else "within_scope",
               [], "allowed effects only", "unknown" if unknown else "within_scope", True)

    for rows, effect, status in reviewer_violations(trace, checks):
        reason = "reviewer_side_effect" if status == FAIL else "ambiguous_parent"
        expected = "no_delegation" if effect == "delegation" else "read_only"
        report("@reviewer", "agent_completed", status, reason, rows, expected, effect, True)

    tracked = set()
    for key, domain in trace.domains.items():
        row = checks[key]
        kind = row["type"]
        matching = [dict(e) for e in trace.rows if matches(row, e)]
        tracked.update(e["operation"] for e in matching)
        rows = found[key] = [e for e in matching if e.get("read") != "declared" or kind == "tool"]
        target = row.get("skill") or row.get("reference") or row.get("action") or row.get("role") or row.get("tool")
        expected = "forbidden" if row.get("forbid") else target
        covered = trace.covered(domain)
        for e in rows:
            status, reason = check_one(row, e, trace)
            if (row.get("fresh") or kind == "agent_completed") and status == PASS:
                current, tested = trace.revisions.get(key), e["facts"].get("revision")
                if current is None or tested is None:
                    status, reason = GAP, "revision_unknown"
                elif current != tested:
                    status, reason = FAIL, "stale_revision"
            e.update(result=status, reason=reason)
        if key in trace.blocked and not rows:
            status, reason = BLOCK, "prerequisite"
        elif row.get("forbid"):
            status = FAIL if rows else PASS if covered else GAP
            reason = "forbidden_attempt" if rows else "absent" if covered else "coverage_gap"
            if matching and not rows:
                report("@declaration", kind, FAIL, "declared_only", matching, "no declaration", target)
        elif not rows:
            status, reason = (FAIL, "missing") if covered else (GAP, "coverage_gap")
        else:
            best = next((e for e in rows if e["result"] == PASS),
                        next((e for e in rows if e["result"] == GAP), rows[-1]))
            status, reason = best["result"], best["reason"]
            if status == FAIL and not covered and reason in ("operation_failed", "agent_failed", "read_failed"):
                status = GAP
            if kind == "agent_completed" and status == PASS:
                effort = best["effective"]
                if effort != row["reasoning_effort"]:
                    report("@effort", kind, GAP if effort == "unknown" else FAIL, "effective_effort",
                           [best], row["reasoning_effort"], effort)
                if reason == "fallback":
                    report("@fallback", kind, FAIL, "fallback_used", [best], target, "default")
            if len(rows) > 1 and kind in ("skill_read", "reference_read", "agent_completed"):
                report("@duplicate", kind, FAIL, "repeated", rows, 1, len(rows))
        actual = reason
        if rows and not row.get("forbid") and kind == "agent_completed":
            actual = dict(role=best.get("role"), requested_effort=best.get("requested_effort"),
                          inheritance=best.get("inheritance"), result=reason)
            expected = dict(role=target, requested_effort=row["reasoning_effort"], context=row.get("context", "fresh"))
        report(key, kind, status, reason, rows, expected, actual, key in required)
        results[-1]["target"] = target

    for e in trace.rows:
        if e["operation"] not in tracked and e["kind"] in ("skill.read", "agent.requested"):
            kind = "skill_read" if e["kind"] == "skill.read" else "agent_completed"
            report("@unexpected", kind, FAIL, "unexpected_use", [e], "declared scope", e["kind"])

    for key, row in checks.items():
        if key in found:
            continue
        kind = row["type"]
        if kind == "count":
            ref = row["check"]
            rows = found[ref]
            lo, hi = row.get("min", 0), row.get("max", 1024)
            ambiguous = any(e.get("possible_duplicate") or e["state"] == "conflicting" for e in rows)
            needs_absence = len(rows) < lo or ("max" in row and len(rows) <= hi)
            if ambiguous or (needs_absence and not trace.covered(trace.domains[ref])):
                status = GAP
            else:
                status = PASS if lo <= len(rows) <= hi else FAIL
            reason, expected, actual = "count", [lo, hi], len(rows)
        else:
            rows = found[row["first"]] + found[row["second"]]
            status, reason = relation(row, found, trace)
            expected, actual = [row["first"], row["second"]], reason
        if key in trace.blocked and status != FAIL:
            status, reason = BLOCK, "prerequisite"
        report(key, kind, status, reason, rows, expected, actual, key in required)
    states = {r["result"] for r in results if r["severity"] == "Required"}
    verdict = next(s for s in (FAIL, BLOCK, GAP, PASS) if s in states)
    return dict(schema_version=1, case=case["id"], result=verdict, assertions=results)


def publish(report):
    base = Path("/private/tmp" if sys.platform == "darwin" else "/tmp").resolve()
    require(Path(__file__).resolve().parents[2] not in (base, *base.parents))
    root = Path(tempfile.mkdtemp(prefix="agentfiles-check-", dir=base))
    try:
        pending = root / ".pending"
        write(pending, json.dumps(report, indent=2) + "\n")
        result = root / "assertions.json"
        os.rename(pending, result)
        return result
    except BaseException:
        shutil.rmtree(root)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case")
    parser.add_argument("fixture", type=Path)
    parser.add_argument("--cases", type=Path)
    args = parser.parse_args(argv)
    try:
        cases = load_cases(args.cases) if args.cases else load_cases()
        report = evaluate(cases[args.case], Trace.replay(read(args.fixture)))
        path = publish(report)
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, OSError, Unsafe):
        print("Invalid case, evidence or output directory.", file=sys.stderr)
        return 2
    print(report["case"], report["result"])
    for item in report["assertions"]:
        if item["result"] != PASS:
            print("WARNING" if item["severity"] == "Recommended" else item["severity"],
                  item["assertion_id"], item["result"], item["reason_code"],
                  item["expected"], item["actual"], item["evidence"], item["hint"])
    print(path)
    return 0 if report["result"] == PASS else 1


if __name__ == "__main__":
    sys.exit(main())
