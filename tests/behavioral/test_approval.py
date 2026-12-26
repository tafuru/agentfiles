"""Budget counterexamples with no real key or provider."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from budget import Blocked, Budget, Policy, balance, preview
from test_budget import SAMPLE, USAGE


class Boundaries(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        config = self.root / "config"
        config.write_bytes(SAMPLE)
        config.chmod(0o600)
        self.p = Policy.load(config)

    def test_ambiguous_cache_charge_retains_hold(self):
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def no_write_details(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                usage = dict(USAGE, input_tokens_details={"cached_tokens": 0})
                return dict(model=self.p.model, usage=usage, status="completed")
            with self.assertRaises((Blocked, KeyError)):
                b.request({}, no_write_details)
        self.assertEqual(balance(self.root), 101000)

    def test_cancellation_invalidates_authority_independently_of_usage(self):
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def delayed(op, body, ticket):
                self.assertTrue(b.active.is_file())
                b.revoke()
                self.assertFalse(b.active.exists())
                b.remain()
            with self.assertRaises(Blocked):
                b.request({}, delayed)
            self.assertEqual(b.calls, 1)
            self.assertEqual(balance(self.root), 1000)

    def test_inconsistent_tokens_keep_previous_reservation(self):
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def send(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                return dict(model=self.p.model, usage=dict(USAGE, input_tokens=1), status="completed")
            with self.assertRaises(Blocked):
                b.request({}, send)
        self.assertEqual(balance(self.root), 101000)

    def test_inconsistent_usage_total_preserves_the_reservation(self):
        with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
            def send(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                return dict(model=self.p.model, usage=dict(USAGE, total_tokens=9999), status="completed")
            with self.assertRaises(Blocked):
                b.request({}, send)
        self.assertEqual(balance(self.root), 101000)

    def test_zero_count_fee_and_unified_limit_for_two_reviewers(self):
        from live import Provider
        from exercises import ENG, REQS
        policy = replace(self.p, counting=0, monthly=125000, case=125000)
        plan, calls = {"case": 7}, []

        def fake(op, payload, path):
            calls.append(op)
            if op == "count":
                return dict(object="response.input_tokens", input_tokens=1000)
            return dict(model=policy.model, usage=USAGE, status="completed", output=[])

        with Budget(self.root, policy, plan, preview(policy, plan)) as b:
            provider = Provider(b, None)
            provider.send = fake
            for role, effort in (("parent", "medium"), (REQS, "medium"), (ENG, "high")):
                provider(role, dict(model=policy.model, reasoning={"effort": effort}))
            with self.assertRaises(Blocked):
                provider("parent", dict(model=policy.model, reasoning={"effort": "medium"}))
        self.assertEqual(calls, ["count", "generate"]*3 + ["count"])
        self.assertEqual(balance(self.root), 3*11200)

    def test_cache_tiers_and_inconsistent_breakdowns(self):
        # Count + ordinary + cached + short write + long write + output, in microdollars.
        settled = 1000 + 300*8 + 160 + 200*10 + 100*20 + 80*40
        for brief, extended, want in [(200, 100, settled), (300, 1, 101000), (True, 299, 101000)]:
            previous = balance(self.root)

            def fake(op, body, ticket):
                if op == "count":
                    return dict(object="response.input_tokens", input_tokens=1000)
                usage = dict(USAGE, input_tokens_details=dict(cached_tokens=400, cache_write_tokens=300,
                             cache_write_tokens_details=dict(ttl_30m_tokens=brief, ttl_12h_tokens=extended)))
                return dict(model=self.p.model, usage=usage, status="completed")

            with Budget(self.root, self.p, {}, preview(self.p, {})) as b:
                if brief == 200:
                    b.request({}, fake)
                else:
                    with self.assertRaises(Blocked):
                        b.request({}, fake)
            self.assertEqual(balance(self.root)-previous, want)

    def test_changed_policy_or_revision_and_stale_consent_rejected_before_lease(self):
        from unittest.mock import patch
        import time
        plan = {"case": 7, "revision": "a"*40}
        code = preview(self.p, plan)
        with self.assertRaises(Blocked), Budget(self.root, self.p, dict(plan, revision="b"*40), code):
            self.fail()
        with self.assertRaises(Blocked), Budget(self.root, replace(self.p, effort="low"), plan, code):
            self.fail()
        with patch("time.time", return_value=time.time() + 901):
            with self.assertRaises(Blocked), Budget(self.root, self.p, plan, code):
                self.fail()
        self.assertFalse((self.root / "usage").exists())

    def test_expiry_during_input_count_prevents_generation(self):
        import json
        from unittest.mock import patch
        issued = 1801440000 + 600
        contacts = []
        with patch("time.time", return_value=issued) as now:
            approval = preview(self.p, {})
            now.return_value += 899
            with Budget(self.root, self.p, {}, approval) as b:
                def send(op, payload, ticket):
                    contacts.append((op, json.loads(ticket.read_bytes())["expires"]))
                    now.return_value += 2
                    return dict(object="response.input_tokens", input_tokens=1000)
                with self.assertRaises(Blocked):
                    b.request({}, send)
        self.assertEqual(contacts, [("count", issued + 900)])
