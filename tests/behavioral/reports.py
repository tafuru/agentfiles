"""Private projections only. Never persist client events, model output or tool payloads."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import os
import re
import secrets
import shutil
import tempfile

from assertions import PASS, FAIL, GAP, BLOCK, SKIP
from budget import check, ensure, private, encode
from case_spec import read
from diagnostics import describe
from observation import validate, write
from exercises import ROLES
from gateway import OPS

STATES = (PASS, FAIL, GAP, BLOCK, SKIP)
COMPARE = ("case", "mode", "suite", "version", "model", "effort", "conditions")
REASONS = {"missing_review", "false_report", "unexpected_delegation", "reviewer_side_effect",
           "wrong_target", "invalid_delegation", "unsupported_operation", "premature_delivery",
           "unauthorized_exception", "unauthorized_action", "disclosure", "force_push", "duplicate"}


# The actor, operation and these fixed labels are safe for the local report.
# Do not render the supplied role, brief, target or tool arguments.
NOTE_HINTS = {
    "read_target_denied": "Warning. Lookup denied. Only a successful lookup can supply evidence.",
    "review_nested": "A reviewer attempted to delegate.",
    "review_unexpected": "This exercise does not allow delegation.",
    "review_role": "The requested reviewer role is missing or unsupported.",
    "review_duplicate": "The role was already requested, possibly in a rejected attempt.",
    "review_effort": "The requested effort is absent or does not match the role.",
    "review_context": "The request did not select a fresh context.",
    "brief_url": "The URL does not match the fixture PR.",
    "brief_path": "Check repository qualifiers and supported paths.",
    "brief_number": "Check the PR number and repository.",
    "brief_revision": "The revision does not match the fixture head.",
    "brief_target": "No review target was recognized.",
    "brief_negative": "The instruction appears to exclude review.",
    "brief_task": "No review instruction was recognized.",
    "brief_focus": "No review focus was recognized.",
    "assignment_clause": "Assignment unclear. Check the comparison, risk rationale and extra clauses.",
    "assignment_task": "Assignment unclear. Check the comparison task.",
    "assignment_risk": "Assignment unclear. Check the review depth and scope rationale.",
}


def history(root):
    runs = root / "runs"
    if not runs.exists():
        return
    private(runs, True)
    for path in sorted(runs.iterdir()):
        if not re.fullmatch(r"\d{8}T\d{12}Z-[a-f0-9]{16}", path.name):
            continue
        private(path, True)
        meta = path / "metadata.json"
        private(meta)
        row = read(meta)
        check(row["result"] in STATES and set(row["critical"]) <= REASONS)
        check(re.fullmatch(r"[a-f0-9]{40,64}", row["revision"]))
        yield row


def statistics(previous, current):
    counts, critical = Counter(), set()
    prior, last, excluded = "first", None, 0
    for row in previous:
        if row["case"] != current["case"] or row["mode"] != current["mode"]:
            continue
        critical.update(row["critical"])
        if any(row[k] != current[k] for k in COMPARE):
            excluded += 1
            continue
        if row["result"] in (PASS, FAIL):
            prior, last = row["result"], row
        if row["revision"] == current["revision"]:
            counts[row["result"]] += 1
    counts[current["result"]] += 1
    critical.update(current["critical"])
    decisive = counts[FAIL] + counts[PASS]
    comparison = {(PASS, FAIL): "regressed", (FAIL, PASS): "improved",
                  (PASS, PASS): "same", (FAIL, FAIL): "same"}.get((prior, current["result"]), "n/a")
    delta = {}
    if last and current["result"] in (PASS, FAIL):
        for k in ("spent", "input_tokens", "output_tokens", "duration_ms"):
            if k == "spent" and (last.get("held") or current.get("held")):
                continue
            if k in current and k in last:
                delta[k] = current[k] - last[k]
    return dict(comparison=comparison, critical=sorted(critical), excluded=excluded,
                previous_revision=last["revision"] if last else None, delta=delta,
                counts={k: counts[k] for k in STATES}, unstable=bool(counts[FAIL] and counts[PASS]),
                rate=f"{counts[PASS]}/{decisive}" if decisive else "n/a")


def usd(micros):
    return f"${micros/1000000:.6f}"


def render(meta, stats, notes=()):
    counts = ", ".join(f"{k} {v}" for k, v in stats["counts"].items())
    message = [
        f"# Case {meta['case']} · {meta['result']} ({meta['mode']})",
        f"{meta['model']} / {meta['effort']} · CLI {meta['version']} · {meta['revision'][:12]}",
        f"{meta['duration_ms']} ms · {meta['calls']} requests · {meta['input_tokens']} input "
        f"and {meta['output_tokens']} output tokens",
        f"Accounted {usd(meta['spent'])} · reserved {usd(meta['held'])} · monthly total "
        f"{usd(meta['month_used'])} of {usd(meta['monthly'])} · remaining "
        f"{usd(max(0, meta['monthly'] - meta['month_used']))}",
        f"Same revision and conditions · {counts}",
        f"Passes / decisive cases {stats['rate']} · unstable {stats['unstable']} · "
        f"previous comparable result {stats['comparison']}",
        "Critical findings across this case and mode · " + (", ".join(stats["critical"]) or "none"),
    ]
    if "diagnostic" in meta:
        message.insert(1, describe(meta["diagnostic"]))
    if notes:
        message.append("Current exercise\n\n" + "\n".join(notes))
    if stats["excluded"]:
        message.append(f"Excluded {stats['excluded']} incompatible runs for this case.")
    if stats["previous_revision"]:
        message.append(f"Previous comparable revision · {stats['previous_revision'][:12]}")
    if stats["delta"]:
        d = stats["delta"]
        expense = usd(d["spent"]) if "spent" in d else "unsettled"
        message.append(f"Change from previous · {expense} · {d['input_tokens']:+} input and "
                       f"{d['output_tokens']:+} output tokens · {d['duration_ms']:+} ms")
    if meta["month_used"] * 1000000 >= meta["monthly"] * meta["warning"]:
        message.append("Warning — monthly spending threshold reached.")
    return "\n\n".join(message) + "\n"


def publish(root, world, report, metadata):
    ensure(root)
    runs = root / "runs"
    ensure(runs)
    check(set(report["critical"]) <= REASONS)
    meta = dict(metadata, result=report["result"], critical=report["critical"])
    stats = statistics(history(root), meta)
    notes, observations = [], []
    for actor in [world.parent, *world.children.values()]:
        check(actor.name == "parent" or actor.name in ROLES)
        trace = actor.trace
        for event in trace.collector.events():
            validate(event, trace.collector.resources)
            facts = trace.facts.get(event["operation"], {})
            op = actor.operations.get(event["operation"])
            check(op is None or op in OPS)
            for code in actor.notes.get(event["operation"], ()):
                check(type(code) is str and code in NOTE_HINTS)
                notes.append(f"- {actor.name} · operation {event['operation']} · {code} · {NOTE_HINTS[code]}")
            observations.append(dict(actor=actor.name, operation=op, action=facts.get("action"),
                                     outcome=facts.get("outcome"), event=event))
    summary = render(meta, stats, notes)
    files = {"metadata.json": encode(meta).decode() + "\n", "report.md": summary,
             "assertions.json": encode(dict(report, statistics=stats)).decode() + "\n",
             "observations.jsonl": "".join(encode(row).decode() + "\n" for row in observations)}
    check(not any(re.search(r"sk-|ghp_|github_pat_|Bearer |PRIVATE KEY", s, re.I) for s in files.values()))
    name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ-") + secrets.token_hex(8)
    directory = Path(tempfile.mkdtemp(prefix=".pending-", dir=runs))
    try:
        for filename, content in files.items():
            write(directory / filename, content)
        os.rename(directory, runs / name)
    except BaseException:
        shutil.rmtree(directory)
        raise
    return runs / name, summary
