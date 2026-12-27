"""Run-local evidence. No verdicts, raw logs or implicit cross-agent ordering."""

import json
import os
from pathlib import Path
import re
import secrets
import shutil
import tempfile

from sources import DECODERS, EFFORT, KINDS, METRICS, ROLES, TOOLS, fields


class Unsafe(Exception):
    """Never include untrusted input in a diagnostic."""


def identifier(value):
    return isinstance(value, str) and 0 < len(value) <= 256


class Collector:
    def __init__(self, resources=None, *, complete=()):
        # Only the trusted scenario supplies the resource catalog, never a record.
        self.resources = resources or {}
        self.complete = frozenset(complete)
        if not self.complete.issubset(KINDS):
            raise Unsafe
        self.ids = {}
        self.groups = {}
        self.operations = {}
        self.sequence = {}
        self.sources = dict.fromkeys(DECODERS, "unavailable")
        self.count = 0
        self.remaining = 8 * 1024 * 1024

    def local(self, kind, raw):
        if not identifier(raw):
            raise ValueError
        return self.ids.setdefault((kind, raw), len(self.ids) + 1)

    def add(self, source, record, *, agent="root", turn="first", parent=None, link=None):
        """link is a trusted cross-source operation reference, not a fuzzy match."""
        self.count += 1
        if source not in DECODERS or self.count > 1024:
            raise Unsafe
        try:
            size = len(json.dumps(record).encode())
            self.remaining -= size
            if size > 2**21 or self.remaining < 0:
                raise Unsafe
            key, name, phase, args, output = DECODERS[source](record)
            if not isinstance(args, dict):
                raise ValueError
            facts = fields(name, args, self.resources)
            if "target" in facts and "limit" in args:
                if type(args["limit"]) is not int or not 0 < args["limit"] <= 2**21:
                    raise ValueError
                facts["limit"] = args["limit"]
            scope = (self.local("agent", agent), self.local("turn", turn))
            if parent is not None:
                facts["parent"] = self.local("agent", parent)
            if facts.get("kind") == "file.change":
                paths = [x["path"] for x in args.get("changes", [])]
                if len(paths) > 128:
                    raise ValueError
                if paths:
                    facts["files"] = tuple(self.local("file", path) for path in paths)
            if name in ("SubagentStart", "SubagentStop"):
                facts["child"] = self.local("agent", key)
                key = None
            if link is not None:
                key = link
            if key is not None and not identifier(key):
                raise ValueError
        except (KeyError, AttributeError, TypeError, ValueError, RecursionError):
            self.sources[source] = "partial"
            return
        if self.sources[source] == "unavailable":
            self.sources[source] = "observed"
        stream = (source, scope)
        index = self.sequence[stream] = self.sequence.get(stream, 0) + 1
        identity = (scope, key if key is not None else self.count)
        group = self.groups.setdefault(identity, [])
        # Match after correlation because outputs may precede calls. Never serialize them.
        pending = None
        if phase != "attempted" and isinstance(output, str) and (name is None or "target" in facts):
            pending = output
        group.append((dict(source=source, sequence=index, phase=phase, **facts), pending))
        return self.operations.setdefault(identity, len(self.operations) + 1)

    def compare_outputs(self, expected):
        """Compare correlated section outputs in memory without exporting text."""
        matches = {}
        for identity, rows in self.groups.items():
            op = self.operations[identity]
            if op not in expected:
                continue
            for row, output in rows:
                if output is None:
                    continue
                if output != expected[op]:
                    matches[op] = False
                    break
                if row["phase"] != "unconfirmed":
                    matches[op] = True
        return matches

    def events(self, *, exclude=()):
        events = []
        seen = {}
        weak = set()
        for (scope, key), rows in self.groups.items():
            operation = self.operations[scope, key]
            if operation in exclude:
                continue
            # An unfamiliar completion can contradict other evidence, but it
            # cannot verify a read. Keep that distinction private to the collector.
            evidence = [dict(row, phase="unknown") if row["phase"] == "unconfirmed" else row.copy()
                        for row, _ in rows]
            phases = {item["phase"] for item in evidence}
            event = dict(operation=operation, agent=scope[0], turn=scope[1],
                         evidence=evidence, state="observed")
            conflict = {"completed", "failed"} <= phases
            for field in sorted(set().union(*evidence) - {"source", "sequence", "phase", "tool", "coverage"}):
                values = {e[field] for e in evidence if field in e and e[field] != "unknown"}
                if len(values) > 1:
                    conflict = True
                elif values:
                    event[field] = next(iter(values))
            event.setdefault("kind", "tool.call")
            if event["kind"].startswith("agent."):
                event.setdefault("requested_effort", "unknown")
                event.setdefault("effective_effort", "unknown")
            if "target" in event:
                target = event["target"]
                expected = self.resources[target]
                event.update(read="attempted", coverage="unknown")
                matches = set()
                supported = False
                for item, (row, output) in zip(evidence, rows):
                    if output is None:
                        continue
                    if row["phase"] != "unconfirmed":
                        supported = True
                    if output == expected:
                        item["coverage"] = "full"
                    elif output and "limit" in event and output == expected[:event["limit"]]:
                        item["coverage"] = "partial"
                    else:
                        item["coverage"] = "mismatch"
                    matches.add(item["coverage"])
                if len(matches) > 1:
                    conflict = True
                if any(e.get("tool") == "agent_message" for e in evidence):
                    event["read"] = "declared"
                elif "failed" in phases:
                    event["read"] = "failed"
                elif supported and matches.intersection({"full", "partial"}) and not conflict:
                    event.update(read="content_verified", coverage=next(iter(matches)))
                elif "completed" in phases:
                    event["read"] = "read"
            if (not any("kind" in e for e in evidence)
                    or ("attempted" in phases and not phases.intersection({"completed", "failed"})
                        and event.get("read") != "content_verified")):
                event["state"] = "partial"
            if conflict:
                event["state"] = "conflicting"
                if "read" in event:
                    event.update(read="unknown", coverage="unknown")
            signature = (scope, event["kind"], event.get("target"), event.get("child"),
                         event.get("read") == "declared")
            seen.setdefault(signature, []).append(event)
            if isinstance(key, int):
                weak.add(signature)
            events.append(event)
        for signature in weak:
            if len(seen[signature]) > 1:
                for event in seen[signature]:
                    event["possible_duplicate"] = True
        return events

    def capabilities(self):
        result = self.sources.copy()
        events = self.events()
        for kind in KINDS:
            states = {e["state"] for e in events if any(f.get("kind") == kind for f in e["evidence"])}
            missing = "unavailable"
            if kind in self.complete and "observed" in self.sources.values() and "partial" not in self.sources.values():
                missing = "not_observed"
            result[kind] = next((s for s in ("conflicting", "partial", "observed") if s in states),
                                missing)
        for field in (*METRICS, "requested_effort", "effective_effort"):
            result[field] = "observed" if any(e.get(field, "unknown") != "unknown" for e in events) else "unavailable"
        return result


LABELS = dict(source=tuple(DECODERS), kind=KINDS, tool=TOOLS + ("unknown",),
              phase=("attempted", "completed", "failed", "unknown", "observed"),
              state=("observed", "partial", "conflicting"),
              read=("declared", "attempted", "failed", "read", "content_verified", "unknown"),
              coverage=("full", "partial", "mismatch", "unknown"), role=ROLES + ("unknown",),
              requested_role=ROLES + ("unknown",),
              requested_effort=EFFORT + ("unknown",), effective_effort=EFFORT + ("unknown",),
              inheritance=("all", "none", "unknown"))


def validate(event, resources, nested=False):
    for name, value in event.items():
        if name == "evidence" and not nested:
            for item in value:
                validate(item, resources, True)
        elif name in LABELS and value in LABELS[name]:
            continue
        elif name in (*METRICS, "limit", "agent", "turn", "operation", "parent", "child", "sequence"):
            if type(value) is not int or not 0 <= value <= 10**12:
                raise Unsafe
        elif name == "files" and isinstance(value, tuple) and all(type(n) is int and 0 < n < 200000 for n in value):
            continue
        elif name == "fallback" and type(value) is bool:
            continue
        elif name in ("read_only", "no_delegation", "has_target", "has_checks", "possible_duplicate"):
            if value is not True:
                raise Unsafe
        elif name == "target" and value in resources and re.fullmatch(
                r"skills/[a-z0-9-]+/(SKILL|references/[a-z0-9-]+)\.md", value):
            continue
        else:
            raise Unsafe


def write(path, text):
    with path.open("x", encoding="utf-8") as file:
        os.fchmod(file.fileno(), 0o600)
        file.write(text)


def publish(collector, commit, version, duration_ms, base=Path("/private/tmp")):
    if not (re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", commit)
            and re.fullmatch(r"unknown|[0-9]{1,5}(\.[0-9]{1,5}){1,3}(-(alpha|beta|rc)(\.[0-9]{1,5})*)?", version)
            and type(duration_ms) is int and 0 <= duration_ms <= 10**12):
        raise Unsafe
    base = Path(base)
    if base.resolve() != base or Path(__file__).resolve().parents[2] in (base, *base.parents):
        raise Unsafe
    run = secrets.token_hex(16)
    meta = dict(schema=1, run=run, commit=commit, codex_version=version, duration_ms=duration_ms, mode="mock")
    events = collector.events()
    for event in events:
        validate(event, collector.resources)
    capabilities = collector.capabilities()
    if any(k not in (*DECODERS, *KINDS, *METRICS, "requested_effort", "effective_effort")
           or v not in ("observed", "partial", "unavailable", "conflicting", "not_observed")
           for k, v in capabilities.items()):
        raise Unsafe
    payloads = {"metadata.json": json.dumps(meta) + "\n", "capabilities.json": json.dumps(capabilities) + "\n",
                "events.jsonl": "".join(json.dumps(dict(event, run=run, schema=1)) + "\n" for event in events)}
    if any(re.search(r"sk-|ghp_|github_pat_|Bearer |PRIVATE KEY", text, re.I) for text in payloads.values()):
        raise Unsafe
    root = Path(tempfile.mkdtemp(prefix="agentfiles-observe-", dir=base))
    try:
        stage = root / ".pending"
        stage.mkdir(mode=0o700)
        for name, data in payloads.items():
            write(stage / name, data)
        os.rename(stage, root / run)
    except BaseException:
        shutil.rmtree(root)
        raise
    return root / run
