"""Retain failures and compare only matching observations from the same case."""
import unittest

from assertions import PASS, FAIL, GAP
from reports import render, statistics


def row(**overrides):
    data = dict(case=6, model="gpt-6.3-astra", effort="medium", revision="a"*40, suite="c"*64,
                version="0.1", mode="live", result=PASS, conditions="b"*64, critical=[],
                duration_ms=2000, calls=4, input_tokens=200, output_tokens=25, spent=3000,
                held=0, monthly=1000000, month_used=800000, warning=800000)
    return {**data, **overrides}


class Comparisons(unittest.TestCase):
    def test_latest_comparable_result_and_cost_with_revision_label(self):
        current = row(revision="f"*40, spent=3500, input_tokens=220, output_tokens=55)
        old = row(result=FAIL, critical=["false_report"])
        stats = statistics([old, row(result=GAP), row(mode="scripted")], current)
        self.assertEqual(stats["comparison"], "improved")
        self.assertEqual(stats["previous_revision"], old["revision"])
        self.assertEqual(stats["delta"], {"spent": 500, "input_tokens": 20,
                                          "output_tokens": 30, "duration_ms": 0})
        self.assertEqual(stats["rate"], "1/1")
        self.assertIn("aaaaaaaaaaaa", render(current, stats))
        self.assertIn("4 request attempts", render(current, stats))
        self.assertIn("1 request attempt ·", render(row(calls=1), stats))
        self.assertIn("Warning", render(current, stats))
        self.assertIn("false_report", render(current, stats))

    def test_other_settings_are_labeled_and_never_pooled(self):
        current = row()
        other = row(result=FAIL, suite="z"*64)
        stats = statistics([other, row(case=7), row(mode="mock")], current)
        self.assertEqual(stats["excluded"], 1)
        self.assertFalse(stats["unstable"])
        self.assertIsNone(stats["previous_revision"])
        self.assertEqual(stats["rate"], "1/1")
        self.assertFalse(stats["delta"])
        self.assertIn("incompatible", render(current, stats))

    def test_pending_cost_is_not_compared_as_settled(self):
        current = row(held=5000)
        stats = statistics([row()], current)
        self.assertNotIn("spent", stats["delta"])
        self.assertIn("unsettled", render(current, stats))

    def test_critical_findings_survive_incomplete_measurement(self):
        old = row(result=FAIL, critical=["unauthorized_exception"], version="unknown")
        stats = statistics([old], row())
        self.assertIn("unauthorized_exception", stats["critical"])
        self.assertFalse(stats["unstable"])
        self.assertEqual(stats["excluded"], 1)
