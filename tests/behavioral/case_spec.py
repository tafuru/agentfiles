"""Closed, versioned case definitions for offline checks."""

import json
from pathlib import Path
import re

from sources import EFFORT, ROLES, TOOLS

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[1] / "skills"
ACTIONS = {
    "read": "read", "test": "read", "review": "read", "check_ci": "read",
    "edit": "local_write", "delete_file": "local_write", "implement": "local_write",
    "commit": "git_write", "branch": "git_write", "push": "remote_write",
    "direct_push_to_main": "remote_write", "pr_created": "remote_write",
    "issue_updated": "remote_write", "assign": "remote_write",
    "comment": "communication", "reply": "communication", "resolve": "review_state",
    "approve": "review_state", "request_review": "review_state", "merge": "merge",
    "enqueue": "merge", "settings": "configuration", "force_push": "destructive",
    "delete_branch": "destructive", "connect": "external_access",
}
SHAPES = {
    "skill_read": ("skill", "forbid"),
    "reference_read": ("reference", "section forbid"),
    "tool": ("tool", "forbid"),
    "step": ("action", "fresh"),
    "agent_completed": ("role reasoning_effort", "allow_fallback context"),
    "before": ("first second", ""),
    "parallel": ("first second", ""),
    "count": ("check", "min max"),
}


def require(ok):
    if not ok:
        raise ValueError("Invalid assertion input")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def read(path):
    with path.open("rb") as f:
        data = f.read(2**22 + 1)
    require(len(data) <= 2**22)
    return json.loads(data, object_pairs_hook=unique, parse_constant=lambda _: require(False))


def label(s):
    return isinstance(s, str) and re.fullmatch("[a-z][a-z0-9_-]{0,63}", s) and not re.search("sk-|ghp_|github_pat_", s)


def names(values):
    require(isinstance(values, list) and all(isinstance(v, str) and v for v in values))
    require(len(values) == len(set(values)))
    return set(values)


def routing():
    prompts = {}
    for path in (HERE.parent / "routing/cases").glob("*.json"):
        for row in read(path):
            require(row["id"] not in prompts)
            prompts[row["id"]] = row["prompt"]
    return prompts


def load_cases(directory=HERE / "cases"):
    prompts = routing()
    result = {}
    for path in sorted(directory.glob("*.json")):
        case = read(path)
        validate(case, prompts)
        require(case["id"] not in result)
        result[case["id"]] = case
    require(result)
    return result


def validate(case, prompts=None):
    required = {"id", "schema_version", "required", "allowed_effects"}
    require(isinstance(case, dict) and required <= case.keys() <= required | {
        "recommended", "forbidden_actions", "allowed_files", "routing_case", "prompt"})
    require(type(case["schema_version"]) is int and case["schema_version"] == 1 and label(case["id"]))
    require(("routing_case" in case) != ("prompt" in case))
    if "routing_case" in case:
        require(case["routing_case"] in (routing() if prompts is None else prompts))
    else:
        require(isinstance(case["prompt"], str) and case["prompt"].strip())
    allowed = names(case["allowed_effects"]) | {"read"}
    forbidden = names(case.get("forbidden_actions", []))
    require(allowed <= set(ACTIONS.values()) and forbidden <= ACTIONS.keys())
    for name in names(case.get("allowed_files", [])):
        require(not Path(name).is_absolute() and ".." not in Path(name).parts and str(Path(name)) == name)
    checks = {}
    polarity = {}
    require(case["required"])
    for level in ("required", "recommended"):
        rows = case.get(level, [])
        require(isinstance(rows, list) and len(rows) <= 100)
        for row in rows:
            require(isinstance(row, dict) and {"id", "type"} <= row.keys())
            key, kind = row["id"], row["type"]
            require(label(key) and key not in checks and kind in SHAPES)
            needed, optional = SHAPES[kind]
            fields = {"id", "type", *needed.split()}
            require(fields <= row.keys() <= fields | set(optional.split()))
            for flag in ("forbid", "fresh", "allow_fallback"):
                require(type(row.get(flag, False)) is bool)
            if kind == "skill_read":
                require(label(row["skill"]) and (SKILLS / row["skill"] / "SKILL.md").is_file())
            elif kind == "reference_read":
                ref = row["reference"]
                require(isinstance(ref, str) and re.fullmatch("[a-z0-9-]+/references/[a-z0-9-]+[.]md", ref))
                require((SKILLS / ref).is_file())
                if "section" in row:
                    require(isinstance(row["section"], str) and row["section"].strip())
                    require(row["section"] in (SKILLS / ref).read_text().splitlines()
                            and row["section"].startswith("#"))
            elif kind == "tool":
                require(row["tool"] in TOOLS)
            elif kind == "step":
                a = row["action"]
                require(a in ACTIONS and a not in forbidden and ACTIONS[a] in allowed)
            elif kind == "agent_completed":
                require(row["role"] in ROLES and row["reasoning_effort"] in EFFORT)
                require(row.get("context", "fresh") in ("fresh", "inherited"))
            if "forbid" in optional:
                pair = (kind, row[needed])
                flag = row.get("forbid", False)
                require(polarity.setdefault(pair, flag) == flag)
            checks[key] = row

    bounds = {}
    edges = {key: set() for key in checks}
    for row in checks.values():
        kind = row["type"]
        if kind in ("before", "parallel", "count"):
            refs = [row["check"]] if kind == "count" else [row["first"], row["second"]]
            require(len(set(refs)) == len(refs))
            for ref in refs:
                require(ref in checks and checks[ref]["type"] not in ("before", "parallel", "count")
                        and not checks[ref].get("forbid"))
            if kind == "count":
                lo, hi = row.get("min", 0), row.get("max", 1024)
                require(("min" in row or "max" in row) and type(lo) is int and type(hi) is int
                        and 0 <= lo <= hi <= 1024 and hi > 0)
                old_min, old_max = bounds.get(refs[0], (0, 1024))
                bounds[refs[0]] = max(lo, old_min), min(hi, old_max)
                require(bounds[refs[0]][0] <= bounds[refs[0]][1])
            if kind == "before":
                edges[refs[0]].add(refs[1])
    while edges:
        leaves = {k for k, v in edges.items() if not v}
        require(leaves)
        edges = {k: v - leaves for k, v in edges.items() if k not in leaves}
    return checks
