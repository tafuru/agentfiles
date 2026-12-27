"""Decode supported record shapes in memory. Never execute captured commands."""

import json
import re


FAILURES = ("failed", "denied", "declined", "rejected", "canceled", "cancelled")
COMPLETIONS = ("completed", "success", "succeeded")


def cli(record):
    event = record["type"]
    if event in ("thread.started", "turn.started", "turn.completed", "turn.failed"):
        return None, event, "failed" if event.endswith("failed") else "observed", record, None
    phase = {"item.started": "attempted", "item.completed": "completed"}[event]
    item = record["item"]
    name = item["type"]
    if item.get("status") in FAILURES or item.get("exit_code") not in (None, 0):
        phase = "failed"
    elif phase == "completed" and item.get("status", "completed") not in COMPLETIONS:
        phase = "unconfirmed"
    if name == "collab_tool_call":
        name = item["tool"]
    if name == "agent_message" and not isinstance(item.get("text"), str):
        raise ValueError
    return item.get("id"), name, phase, item, item.get("aggregated_output")


def hook(record):
    event = record["hook_event_name"]
    if event in ("SubagentStart", "SubagentStop"):
        return record["agent_id"], event, "observed", record, None
    phase = {"PreToolUse": "attempted", "PostToolUse": "completed", "PostToolUseFailure": "failed"}[event]
    return (record.get("tool_use_id"), record["tool_name"], phase,
            record.get("tool_input", {}), record.get("tool_response"))


def session(record):
    if record["type"] != "response_item":
        raise ValueError
    item = record["payload"]
    failed = item.get("status") in FAILURES
    if item["type"] == "function_call_output":
        phase = "failed" if failed else "unknown"
        if not failed and item.get("status", "completed") not in COMPLETIONS:
            phase = "unconfirmed"
        return item["call_id"], None, phase, {}, item.get("output")
    if item["type"] != "function_call":
        raise ValueError
    phase = "failed" if failed else "attempted"
    return item["call_id"], item["name"], phase, json.loads(item["arguments"]), None


DECODERS = {"cli": cli, "hook": hook, "session": session}
EFFORT = ("none", "minimal", "low", "medium", "high", "xhigh")
ROLES = ("default", "worker", "explorer", "requirements-reviewer", "engineering-reviewer",
         "security-reviewer", "performance-reviewer", "test-reviewer")
TOOLS = ("command_execution", "exec_command", "Bash", "read_file", "Read", "apply_patch",
         "file_change", "spawn_agent", "wait_agent", "close_agent", "send_message",
         "SubagentStart", "SubagentStop", "agent_message", "error")
KINDS = ("thread.started", "turn.started", "turn.completed", "turn.failed", "skill.read",
         "reference.read", "file.change", "external.write", "agent.requested", "agent.started",
         "agent.completed", "tool.call", "message", "diagnostic")
METRICS = ("input_tokens", "output_tokens", "cached_input_tokens", "duration_ms")


def fields(name, args, resources):
    if name is None:
        return {}
    if name not in TOOLS and name not in KINDS[:4]:
        raise ValueError
    result = dict(kind=name if name in KINDS else "tool.call", tool=name if name in TOOLS else "unknown")
    usage = args.get("usage") or {}
    for key in METRICS:
        n = args.get(key) if key == "duration_ms" else usage.get(key)
        if type(n) is int and 0 <= n <= 10**12:
            result[key] = n
    path = None
    if name == "agent_message":
        result.update(kind="message")
        match = re.fullmatch(r"\$([a-z0-9-]+)", args.get("text", ""))
        if match:
            path = f"skills/{match[1]}/SKILL.md"
    elif name == "error":
        result.update(kind="diagnostic")
    elif name in ("Read", "read_file"):
        path = args.get("file_path", args.get("path"))
        if not isinstance(path, str) or path not in resources:
            raise ValueError
    elif name in ("command_execution", "Bash", "exec_command"):
        cmd = args.get("command", args.get("cmd", ""))
        if not isinstance(cmd, str) or not cmd.strip():
            raise ValueError
        match = re.fullmatch(r"cat (?:-- )?([a-zA-Z0-9_./-]+)", cmd)
        if match:
            path = match[1]
        elif re.match(r"^(?:gh (?:pr|issue) (?:create|merge|edit|comment)|git push)(?: |$)", cmd):
            result.update(kind="external.write")
    elif name in ("file_change", "apply_patch"):
        result.update(kind="file.change")
    elif name in ("spawn_agent", "SubagentStart", "SubagentStop"):
        result["kind"] = {"spawn_agent": "agent.requested", "SubagentStart": "agent.started",
                          "SubagentStop": "agent.completed"}[name]
        role = args.get("agent_type")
        result["role"] = role if role in ROLES else "unknown"
        effort = args.get("reasoning_effort")
        key = "requested_effort" if name == "spawn_agent" else "effective_effort"
        result[key] = effort if effort in EFFORT else "unknown"
        if name != "spawn_agent" and "requested_role" in args:
            requested = args["requested_role"]
            result["requested_role"] = requested if requested in ROLES else "unknown"
            if role == "default" and requested in ROLES:
                result["fallback"] = requested != role
        if name == "spawn_agent":
            fork = args.get("fork_turns")
            result["inheritance"] = fork if fork in ("all", "none") else "unknown"
            message = args.get("message", "").lower()
            for flag, pattern in (("read_only", r"\bread[ -]only\b"), ("no_delegation", r"\bdo not delegate\b"),
                                  ("has_target", r"\b(?:target|diff|commit)\b"),
                                  ("has_checks", r"\b(?:verify|check|test)\b")):
                if re.search(pattern, message):
                    result[flag] = True
    if path and path in resources:
        result.update(kind="skill.read" if path.endswith("/SKILL.md") else "reference.read", target=path)
    return result
