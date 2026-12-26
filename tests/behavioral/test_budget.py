"""Offline payment controls. No keychain interaction or network."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from budget import LIMIT, Blocked, Budget, Policy, balance, encode, preview, month


SAMPLE = b"""
[model]
name = "gpt-6.3-astra"
reasoning_effort = "medium"
[execution]
live_subagents = true
require_confirmation = true
parallelism = 1
retries = 0
max_seconds = 180
max_calls = 12
max_tokens = 50000
max_output_tokens = 2000
[budget]
monthly_usd = 2
case_usd = 1
warning_threshold = 0.8
count_ceiling_usd = 0.001
[credentials]
provider = "keychain"
service = "test"
account = "synthetic-test-account-marker"
"""
USAGE = {"input_tokens": 1000, "output_tokens": 80, "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0}}


def midmonth():
    # Ordinary leases need room before UTC rollover. Keep monotonic time real.
    return patch("time.time", return_value=1781481600.0)  # June 15, 2026 UTC


class Costs(unittest.TestCase):
    def setUp(self):
        self.enterContext(midmonth())
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.config = self.root / "client"
        self.config.write_bytes(SAMPLE)
        self.config.chmod(0o600)
        self.policy = Policy.load(self.config)
        self.plan = dict(revision="a"*40, case=6)
        self.code = preview(self.policy, self.plan)

    def lease(self, code=None):
        return Budget(self.root, self.policy, self.plan, code or self.code)

    def test_preview_needs_consent_and_cannot_be_reused(self):
        self.assertEqual(balance(self.root), 0)
        self.assertFalse((self.root / "usage").exists())
        with self.assertRaises(Blocked), self.lease("invalid"):
            self.fail()
        with self.lease():
            pass
        with self.assertRaises(Blocked), self.lease():
            self.fail()
        self.plan["case"] = 7
        with self.assertRaises(Blocked), self.lease():
            self.fail()

    def test_generation_reserves_before_sending(self):
        calls = []
        payload = dict(input=[], model=self.policy.model, tools=[dict(type="function", name="exercise")],
                       reasoning=dict(effort="medium"), instructions="Check the fixture.")
        original = encode(payload)
        shared = dict(payload, parallel_tool_calls=False)

        def send(op, body, ticket):
            calls.append(op)
            self.assertTrue(ticket.is_file())
            self.assertGreater(balance(self.root), 0)
            if op == "count":
                self.assertEqual(encode(body), encode(shared))
                return dict(object="response.input_tokens", input_tokens=1000)
            self.assertEqual(encode(body), encode(dict(shared, max_output_tokens=self.policy.output,
                                                       store=False, service_tier="default")))
            self.assertEqual(balance(self.root), 101000)
            return dict(model=self.policy.model, service_tier="default", status="completed", usage=USAGE)

        with self.lease() as b:
            b.request(payload, send)
            self.assertEqual(encode(payload), original)
            self.assertEqual(b.calls, 2)
            self.assertEqual(b.tokens, 1080)
        self.assertEqual(calls, ["count", "generate"])
        self.assertEqual(balance(self.root), 12200)
        self.assertNotIn("synthetic", (self.root / "usage" / (month()+".json")).read_text())

    def test_size_limit_includes_shared_tool_setting_before_reserving(self):
        room = LIMIT - 512 - len(encode(dict(input="", parallel_tool_calls=False)))
        calls = []

        def send(op, body, ticket):
            calls.append(op)
            if op == "count":
                return dict(object="response.input_tokens", input_tokens=1000)
            return dict(model=self.policy.model, service_tier="default", status="completed", usage=USAGE)

        with self.lease() as b:
            with self.assertRaises(Blocked):
                b.request(dict(input="x" * (room + 1)), send)
            self.assertEqual(b.diagnostic, dict(phase="count", reason="size_limit"))
            self.assertEqual((calls, balance(self.root)), ([], 0))
        with self.lease(preview(self.policy, self.plan)) as b:
            b.request(dict(input="x" * room), send)
        self.assertEqual(calls, ["count", "generate"])

    def test_receiver_drops_connection_after_acceptance(self):
        for phase in ["count", "generate"]:
            calls = []
            previous = balance(self.root)

            def drop(op, body, ticket):
                calls.append(op)
                if op == phase:
                    raise TimeoutError
                return dict(object="response.input_tokens", input_tokens=1000)

            with self.lease(preview(self.policy, self.plan)) as b:
                with self.assertRaises(TimeoutError):
                    b.request({}, drop)
                with self.assertRaises(Blocked):
                    b.request({}, drop)
            self.assertEqual(calls.count(phase), 1)
            self.assertEqual(balance(self.root) - previous, 1000 if phase == "count" else 101000)
            self.assertFalse((self.root / "usage/ticket").exists())

    def test_reject_unsafe_configuration(self):
        for old, new in [(b"retries = 0", b"retries = 2"), (b"2\ncase", b"nan\ncase"),
                         (b"= 0.001", b"= -1"), (b"gpt-6.3-astra", b"auto"),
                         (b"medium", b"unknown"), (b"true", b"1"), (b"0.8", b"1.1")]:
            self.config.write_bytes(SAMPLE.replace(old, new))
            with self.assertRaises(Blocked):
                Policy.load(self.config)
        self.config.write_bytes(SAMPLE)
        self.config.chmod(0o644)
        with self.assertRaises(Blocked):
            Policy.load(self.config)

    def test_no_unbounded_or_uncertain_requests(self):
        for count in [True, -1, 990000, 49000]:
            with self.lease(preview(self.policy, self.plan)) as b:
                with self.assertRaises(Blocked):
                    b.request({}, lambda *args: dict(object="response.input_tokens", input_tokens=count))
                self.assertEqual(b.calls, 1)

    def test_single_writer_and_warning(self):
        from dataclasses import replace
        self.policy = replace(self.policy, monthly=105000, case=105000)
        with self.lease(preview(self.policy, self.plan)) as b:
            with self.assertRaises(BlockingIOError), self.lease(preview(self.policy, self.plan)):
                self.fail()
            def receive(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                self.assertTrue(b.warning)
                return dict(model=self.policy.model, service_tier="default", status="completed",
                            usage=dict(USAGE, output_tokens=1980))
            b.request({}, receive)
            self.assertTrue(b.warning)
            with self.assertRaises(Blocked):
                b.request({}, receive)
            self.assertEqual(b.calls, 2)
        self.assertEqual(balance(self.root), 88200)

    def test_reject_replay_after_utc_rollover(self):
        with patch("time.time", return_value=1801440000 - 50):
            code = preview(self.policy, self.plan)
            with self.assertRaises(Blocked), self.lease(code):
                self.fail()
        with patch("time.time", return_value=1801440000 + 10):
            with self.assertRaises(Blocked), self.lease(code):
                self.fail()

    def test_symlink_does_not_redirect_ledger(self):
        (self.root / "usage").symlink_to(self.root)
        with self.assertRaises(Blocked), self.lease():
            self.fail()

    def test_unknown_usage_cannot_release_reserved_amount(self):
        with self.lease() as b:
            def send(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                return dict(model=self.policy.model, service_tier="default", status="completed", usage={})
            with self.assertRaises((Blocked, KeyError)):
                b.request({}, send)
            self.assertEqual(balance(self.root), 101000)
