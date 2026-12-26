"""Synthetic controls for the manual observation path."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import runner
from observation import Collector, Unsafe, publish

SECRET = "sk-synthetic-secret-never-persist"
SKILL = "skills/code-review/SKILL.md"
REF = "skills/code-review/references/reviewers.md"
COMMIT = "a" * 40


def hook(name, key, **args):
    return dict(hook_event_name=name, tool_use_id=key, tool_name="Read", tool_input=args)


def session(key, output):
    return dict(type="response_item", payload=dict(type="function_call_output", call_id=key, output=output))


def cli(key, target=SKILL):
    return dict(type="item.started", item=dict(type="command_execution", id=key, command="cat " + target))


class Evidence(unittest.TestCase):
    def setUp(self):
        self.c = Collector({SKILL: "fixture", REF: "reference"})

    def test_sources(self):
        c = self.c
        c.add("cli", cli("1"))
        c.add("hook", hook("PostToolUse", "1", file_path=SKILL))
        c.add("session", session("1", "fixture"))
        event, = c.events()
        self.assertEqual(event["read"], "content_verified")
        self.assertEqual(event["coverage"], "full")
        self.assertEqual([x["source"] for x in event["evidence"]], ["cli", "hook", "session"])
        c.add("cli", cli("2"))
        c.add("session", session("2", "different"))
        self.assertEqual(c.events()[1]["read"], "attempted")
        c.add("hook", hook("PostToolUseFailure", "1", file_path=SKILL))
        self.assertEqual(c.events()[0]["state"], "conflicting")
        self.assertEqual(len(c.events()), 2)

    def test_empty_read_evidence(self):
        for expected, output, read, coverage, evidence in (
            ("", "", "content_verified", "full", "full"),
            ("", None, "read", "unknown", None),
            ("fixture", "", "read", "unknown", "mismatch"),
        ):
            with self.subTest(expected=expected, output=output):
                collector = Collector({SKILL: expected})
                collector.add("hook", dict(hook("PostToolUse", "x", file_path=SKILL), tool_response=output))
                event, = collector.events()
                self.assertEqual((event["read"], event["coverage"]), (read, coverage))
                self.assertEqual(event["evidence"][0].get("coverage"), evidence)

    def test_evidence_levels(self):
        c = self.c
        c.add("cli", dict(type="item.completed", item=dict(type="agent_message", text="$code-review")))
        c.add("hook", hook("PostToolUse", "a", file_path=REF))
        c.add("hook", dict(hook("PostToolUse", "b", file_path=REF, limit=3), tool_response="ref"))
        self.assertEqual([e["read"] for e in c.events()], ["declared", "read", "content_verified"])
        self.assertEqual(c.events()[-1]["coverage"], "partial")
        self.assertEqual(c.events()[1]["kind"], "reference.read")

    def test_incomplete_read_cannot_support_absence(self):
        c = Collector({SKILL: "fixture"}, complete=["skill.read"])
        c.add("hook", hook("PreToolUse", "x"))
        self.assertEqual(c.capabilities()["hook"], "partial")
        self.assertNotEqual(c.capabilities()["skill.read"], "not_observed")

    def test_session_prefix(self):
        c = self.c
        c.add("session", session("x", "fix"))
        c.add("session", dict(type="response_item", payload=dict(type="function_call",
              name="read_file", call_id="x", arguments=json.dumps(dict(path=SKILL, limit=3)))))
        event, = c.events()
        self.assertEqual(event["read"], "content_verified")
        self.assertEqual(event["coverage"], "partial")

    def test_disagreeing_content(self):
        c = self.c
        c.add("hook", dict(hook("PostToolUse", "x", file_path=SKILL), tool_response=SECRET))
        c.add("session", session("x", "fixture"))
        event, = c.events()
        self.assertEqual(event["state"], "conflicting")
        self.assertEqual(event["read"], "unknown")
        self.assertNotIn(SECRET, json.dumps(event))

    def test_start_placeholder_is_not_a_result(self):
        start = cli("x")
        start["item"]["aggregated_output"] = ""
        self.c.add("cli", start)
        end = cli("x")
        end["type"] = "item.completed"
        end["item"]["aggregated_output"] = "fixture"
        self.c.add("cli", end)
        event, = self.c.events()
        self.assertEqual(event["state"], "observed")
        self.assertEqual(event["read"], "content_verified")

    def test_scope(self):
        c = self.c
        c.add("cli", cli("x"))
        c.add("cli", cli("x"), agent="child", parent="root")
        c.add("cli", cli("x"), turn="second")
        c.add("hook", hook("PreToolUse", None, file_path=SKILL))
        root, child, second, weak = c.events()
        self.assertEqual(child["parent"], root["agent"])
        self.assertNotEqual(child["agent"], root["agent"])
        self.assertNotEqual(second["turn"], root["turn"])
        self.assertTrue(weak["possible_duplicate"])
        self.assertEqual(child["evidence"][0]["sequence"], 1)

    def test_delegation(self):
        self.c.add("session", dict(type="response_item", payload=dict(type="function_call",
                   name="spawn_agent", call_id=SECRET, arguments=json.dumps(dict(
                       agent_type="test-reviewer", reasoning_effort="high", fork_turns="none",
                       message="Read-only. Do not delegate. " + SECRET)))))
        event, = self.c.events()
        self.assertEqual(event["requested_effort"], "high")
        self.assertEqual(event["effective_effort"], "unknown")
        self.assertTrue(event["read_only"])
        self.assertTrue(event["no_delegation"])
        self.assertNotIn(SECRET, json.dumps(event))

    def test_conflicting_targets_and_explicit_link(self):
        self.c.add("cli", cli("local"), link="common")
        self.c.add("hook", hook("PostToolUse", "remote", file_path=REF), link="common")
        event, = self.c.events()
        self.assertEqual(event["state"], "conflicting")
        self.assertEqual(self.c.capabilities()["reference.read"], "conflicting")
        self.assertEqual(self.c.capabilities()["skill.read"], "conflicting")

    def test_lifecycle_and_side_effects(self):
        c = Collector(complete=["agent.completed"])
        c.add("hook", dict(hook_event_name="SubagentStart", agent_id=SECRET, agent_type="default",
                           requested_role="engineering-reviewer", reasoning_effort="medium"))
        c.add("cli", dict(type="item.started", item=dict(type="command_execution", command="gh pr create")),
              agent=SECRET, parent="root")
        c.add("cli", dict(type="item.completed", item=dict(type="file_change", changes=[{"path": SECRET}])))
        self.assertEqual(c.capabilities()["agent.completed"], "not_observed")
        c.add("hook", dict(hook_event_name="SubagentStop", agent_id=SECRET))
        start, write, change, stop = c.events()
        self.assertEqual(start["child"], stop["child"])
        self.assertEqual(start["child"], write["agent"])
        self.assertTrue(start["fallback"])
        self.assertEqual(start["effective_effort"], "medium")
        self.assertEqual(write["kind"], "external.write")
        self.assertEqual(write["state"], "partial")
        self.assertEqual(change["kind"], "file.change")
        self.assertEqual(len(change["files"]), 1)
        self.assertNotIn(SECRET, json.dumps(change))

    def test_coverage(self):
        c = self.c
        self.assertEqual(c.capabilities()["hook"], "unavailable")
        c.add("cli", {"type": "unexpected"})
        self.assertEqual(c.capabilities()["cli"], "partial")
        c.add("cli", dict(type="turn.completed", usage=dict(input_tokens=25, output_tokens=True)))
        self.assertEqual(c.events()[0]["input_tokens"], 25)
        self.assertNotIn("output_tokens", c.events()[0])
        self.assertNotIn("not_observed", c.capabilities().values())
        with self.assertRaises(Unsafe):
            c.add("hook", {"payload": "x" * (2**21)})


class Storage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.c = Collector()
        self.c.add("cli", dict(type="item.completed", item=dict(type="agent_message", text=SECRET,
                   id=SECRET, extra=SECRET)), agent=SECRET, turn=SECRET)

    def save(self):
        return publish(self.c, COMMIT, "1.2.3", 42, self.root)

    def test_requested_role_uses_closed_labels(self):
        for role in ("engineering-reviewer", SECRET):
            self.c.add("hook", dict(hook_event_name="SubagentStart", agent_id=role,
                       agent_type="default", requested_role=role))
        data = (self.save() / "events.jsonl").read_text()
        self.assertNotIn(SECRET, data)
        events = [json.loads(line) for line in data.splitlines()]
        self.assertEqual(events[1]["requested_role"], "engineering-reviewer")
        self.assertEqual(events[2]["evidence"][0]["requested_role"], "unknown")

    def test_private_and_atomic(self):
        import observation
        write = observation.write

        def broken(*args):
            write(*args)
            raise OSError
        for name, effect in (("write", broken), ("os.rename", KeyboardInterrupt)):
            with patch("observation." + name, side_effect=effect), self.assertRaises((OSError, KeyboardInterrupt)):
                self.save()
            self.assertFalse(list(self.root.iterdir()))
        directory = self.save()
        self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
        self.assertEqual({p.name for p in directory.iterdir()}, {"events.jsonl", "metadata.json", "capabilities.json"})
        for path in directory.iterdir():
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertNotIn(SECRET, path.read_text())
        self.assertEqual(json.loads((directory / "capabilities.json").read_text())["session"], "unavailable")
        self.assertNotEqual(self.save(), directory)

    def test_reject(self):
        with self.assertRaises(Unsafe):
            publish(self.c, COMMIT, SECRET, 42, self.root)
        with patch.object(self.c, "events", return_value=[{"kind": SECRET}]), self.assertRaises(Unsafe):
            self.save()
        self.assertFalse(list(self.root.iterdir()))

    def test_symlink_and_secret_rejection(self):
        link = self.root / "alias"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(Unsafe):
            publish(self.c, COMMIT, "unknown", 1, link)
        target = "skills/" + SECRET + "/SKILL.md"
        c = Collector({target: "fixture"})
        c.add("cli", cli("x", target))
        with self.assertRaises(Unsafe):
            publish(c, COMMIT, "unknown", 1, self.root)
        self.assertEqual(list(self.root.iterdir()), [link])

    def test_output_limit(self):
        root = self.root
        (root / "workspace").mkdir()

        def run(n):
            return runner.execute([sys.executable, "-I", "-c", f"import sys; sys.stdout.write('x'*{n})"], root, {}, 5)
        limit = 2 * 1024 * 1024
        self.assertEqual(len(run(limit)[1]), limit)
        with self.assertRaises(runner.Blocked):
            run(limit + 1)
        self.assertEqual(run(1), (0, b"x"))
