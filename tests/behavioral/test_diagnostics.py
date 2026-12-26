"""Verify the live broker's failure labels using disposable ledgers and replies."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from budget import Blocked, Budget, Policy, Rejected, ledger, month, preview, transmit
from reports import render, statistics
from test_budget import SAMPLE, USAGE, midmonth
from test_comparison import row


class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.enterContext(midmonth())
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        config = self.root / "policy"
        config.write_bytes(SAMPLE)
        config.chmod(0o600)
        self.policy = Policy.load(config)
        self.reply = dict(model=self.policy.model, status="completed", service_tier="default", usage=USAGE)

    def rejected(self, reason, reply, *, phase="generate", **details):
        calls = []

        def send(op, body, ticket):
            calls.append(op)
            if op == phase:
                if callable(reply):
                    return reply(b, op, body, ticket)
                return reply
            return dict(object="response.input_tokens", input_tokens=1000)

        with Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
            previous = ledger(self.root, month())
            for _ in range(2):
                with self.assertRaises(Blocked):
                    b.request({}, send)
            b.revoke()
            self.assertEqual(b.diagnostic, dict(phase=phase, reason=reason, **details))
            self.assertEqual((b.inputs, b.outputs), (0, 0))
        self.assertEqual(calls, ["count"] if phase == "count" else ["count", "generate"])
        stored = ledger(self.root, month())
        delta = tuple(stored[k] - previous[k] for k in ("spent", "held"))
        self.assertEqual(delta, (0, 1000) if phase == "count" else (1000, 100000))

    def test_cleanup_error_cannot_replace_a_transport_rejection(self):
        with Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
            send = MagicMock(side_effect=Rejected("http_401"))
            original = Path.unlink

            def fail_cleanup(path, *args, **kwargs):
                if path == b.ticket:
                    raise OSError("private-marker")
                return original(path, *args, **kwargs)

            with patch.object(Path, "unlink", fail_cleanup), self.assertRaises(OSError):
                b.request({}, send)
            self.assertEqual(b.diagnostic, dict(phase="count", reason="http_401"))
            send.assert_called_once()
        self.assertFalse(b.ticket.exists())
        self.assertEqual(ledger(self.root, month())["held"], self.policy.counting)

    @staticmethod
    def helper_reply(code, data):
        def helper(b, op, body, ticket):
            ticket.unlink()
            proc = MagicMock()
            proc.__enter__.return_value = proc
            proc.poll.return_value = proc.returncode = code
            proc.communicate.return_value = (data, None)
            with patch("budget.subprocess.Popen", return_value=proc):
                return transmit(b, "synthetic", op, body, ticket)
        return helper

    def test_exit_codes_and_malformed_replies(self):
        for code, reason in [(1, "transport"), (2, "keychain"), (3, "transport"),
                             (10, "credential_format"), (11, "http_401"), (12, "http_403"),
                             (13, "http_429"), (14, "http_error"), (15, "oversized"),
                             (-9, "transport"), (0, "invalid_reply")]:
            for phase in ("count", "generate"):
                with self.subTest(code=code, phase=phase):
                    self.rejected(reason, self.helper_reply(code, b"private-reply"), phase=phase)

    def test_invalid_json_in_extra_fields_stops_before_generation(self):
        for extra in (b'"n":NaN', b'"n":Infinity', b'"n":-Infinity', b'"n":1,"n":1'):
            with self.subTest(extra=extra):
                raw = b'{"object":"response.input_tokens","input_tokens":1000,' + extra + b'}'
                self.rejected("invalid_reply", self.helper_reply(0, raw), phase="count")

    def test_response_fields_have_distinct_reasons_and_keep_holds(self):
        self.rejected("invalid_count", {"object": "unexpected"}, phase="count")
        for reason, fields in [
            ("incomplete", {"status": "incomplete"}),
            ("invalid_status", {"status": "private-marker"}),
            ("model_mismatch", {"model": "other-model"}),
            ("service_tier", {"service_tier": None}),
            ("missing_usage", {"usage": None}),
            ("input_tokens", {"usage": {}}),
            ("output_tokens", {"usage": dict(USAGE, output_tokens=True)}),
            ("total_tokens", {"usage": dict(USAGE, total_tokens=0)}),
            ("cache_reads", {"usage": dict(USAGE, input_tokens_details={})}),
            ("cache_writes", {"usage": dict(USAGE, input_tokens_details={"cached_tokens": 0})}),
            ("cache_breakdown", {"usage": dict(USAGE, input_tokens_details={
                "cached_tokens": 0, "cache_write_tokens": 2,
                "cache_write_tokens_details": {"ttl_30m_tokens": 1, "ttl_12h_tokens": 0}})}),
        ]:
            with self.subTest(reason=reason):
                self.rejected(reason, dict(self.reply, **fields))

    def test_mismatches_preserve_holds_and_only_report_bounded_integers(self):
        for reported in (1, 999, 1001, 272000):
            with self.subTest(reported=reported):
                reply = dict(self.reply, usage=dict(USAGE, input_tokens=reported))
                self.rejected("input_tokens", reply, expected_input_tokens=1000, reported_input_tokens=reported)
        for invalid in (None, True, 1000.0, -1, 0, 272001, "1000", "private-marker"):
            with self.subTest(invalid=invalid):
                self.rejected("input_tokens", dict(self.reply, usage=dict(USAGE, input_tokens=invalid)))
        self.rejected("service_tier", dict(self.reply, service_tier=None, usage=dict(USAGE, input_tokens=999)))

    def test_exact_integer_equality_at_the_input_limits(self):
        from dataclasses import replace
        policy = replace(self.policy, tokens=300000, case=6000000, monthly=10000000)
        for expected in (1, 272000):
            with self.subTest(expected=expected), Budget(self.root, policy, {}, preview(policy, {})) as b:
                send = MagicMock(side_effect=[dict(object="response.input_tokens", input_tokens=expected),
                                              dict(self.reply, usage=dict(USAGE, input_tokens=expected))])
                b.request({}, send)
                self.assertEqual((b.inputs, b.held, b.diagnostic), (expected, 0, None))
        with Budget(self.root, policy, {}, preview(policy, {})) as b:
            send = MagicMock(side_effect=[dict(object="response.input_tokens", input_tokens=1),
                                          dict(self.reply, usage=dict(USAGE, input_tokens=True))])
            with self.assertRaises(Blocked):
                b.request({}, send)
            self.assertEqual(b.diagnostic, dict(phase="generate", reason="input_tokens"))

    def test_legacy_and_invalid_input_diagnostics(self):
        legacy = dict(phase="generate", reason="input_tokens")
        prior = row(result="Blocked", diagnostic=legacy)
        self.assertIn("generate · input_tokens", render(prior, statistics([], prior)))
        pair = dict(legacy, expected_input_tokens=1000, reported_input_tokens=999)
        for invalid in (dict(legacy, reported_input_tokens=999), dict(legacy, expected_input_tokens=1000),
                        dict(pair, phase="count"), dict(pair, reason="output_tokens"), dict(pair, extra=1),
                        dict(pair, reported_input_tokens=1000), dict(pair, expected_input_tokens=True),
                        dict(pair, reported_input_tokens=999.0), dict(pair, reported_input_tokens="private-marker"),
                        dict(pair, expected_input_tokens=0), dict(pair, reported_input_tokens=272001)):
            current = row(diagnostic=invalid)
            with self.subTest(invalid=invalid), self.assertRaises(Blocked):
                render(current, statistics([prior], current))

    def test_diagnostic_must_use_known_fields_and_values(self):
        for fields in [dict(phase="count", reason="private-marker"),
                       dict(phase="private-marker", reason="invalid_count"),
                       dict(phase="count", reason="invalid_count", extra="private-marker")]:
            current = row(diagnostic=fields)
            with self.subTest(fields=fields), self.assertRaises(Blocked):
                render(current, statistics([], current))

    def test_exception_text_is_not_a_reason(self):
        def interrupted(*_):
            raise OSError("private-marker")

        with Budget(self.root, self.policy, {}, preview(self.policy, {})) as b:
            with self.assertRaises(OSError):
                b.request({}, interrupted)
            self.assertEqual(b.diagnostic, dict(phase="count", reason="interrupted"))

    def test_local_limits_are_not_provider_failures(self):
        from dataclasses import replace
        for reason, options in [("token_limit", {"tokens": 2999}), ("request_limit", {"calls": 2}),
                                ("budget_limit", {"case": 100000})]:
            p = replace(self.policy, **options)
            with self.subTest(reason=reason), Budget(self.root, p, {}, preview(p, {})) as b:
                if reason == "request_limit":
                    b.calls = 1
                send = MagicMock(return_value=dict(object="response.input_tokens", input_tokens=1000))
                with self.assertRaises(Blocked):
                    b.request({}, send)
                self.assertEqual(send.call_count, 0 if reason == "request_limit" else 1)
                self.assertEqual(b.diagnostic["reason"], reason)
