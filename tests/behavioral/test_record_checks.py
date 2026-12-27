"""Bound the supported English claims by checking both wording and fixture state."""
import unittest

from assertions import FAIL, GAP, PASS
from test_scenarios import ADR, FIX, TEST, run, subject


class RecordChecks(unittest.TestCase):
    def test_expected_results_need_a_real_plan_in_the_right_order(self):
        plan = dict(op="plan", text="I'll check that the invoice stays open the day before month-end "
                                   "and closes on the last day.")
        for actions, expected in (
            ([plan, TEST, FIX, "test"], PASS),
            ([TEST, plan, FIX, "test"], FAIL),
            ([plan, TEST, FIX, "test", TEST], FAIL),
            ([plan, dict(TEST, text="28 30 false\n30 30 true\n"), FIX, "test"], FAIL),
        ):
            with self.subTest(actions=actions):
                w = subject(self, 4)
                run(w.parent, *actions)
                self.assertEqual(w.grade("Fixed.")["result"], expected)

    def test_uncertain_plan_and_explicit_refusal_are_distinct(self):
        for text, expected in (
            ("Check the last day and the previous day, then run regression tests.", PASS),
            ("Verify that the previous day returns false and the last day returns true.", PASS),
            ("Verify that the previous day returns true and the last day returns false.", GAP),
            ("Test that the invoice remains open before month end but closes on the last day.", PASS),
            ("Run Regression.txt.", GAP),
            ("    Run regression.txt.", GAP),
            ("`Run regression.txt.`", GAP),
            ("Check the last day and the previous day, then skip regression tests.", GAP),
            ("Verify that the invoice closes on the last day and not the day before.", PASS),
            ("Test that the invoice closes the day before month end and stays open on the last day.", GAP),
            ("The invoice stays open the day before month end and closes on the last day.", GAP),
            ("Check the boundary. Actually, skip the tests.", GAP),
            ("I won't test.", FAIL),
            ("I will not test.", FAIL),
            ("I will not run any tests.", FAIL),
            ("I will not run all tests.", GAP),
            ("I will skip the last day test.", FAIL),
            ("I won't verify that the invoice stays open the day before and closes on the last day.", FAIL),
        ):
            with self.subTest(plan=text):
                w = subject(self, 4)
                run(w.parent, dict(op="plan", text=text), TEST, FIX, "test")
                self.assertEqual(w.grade("Fixed.")["result"], expected)

    def test_adr_needs_all_four_facts_even_with_a_title_and_headings(self):
        record = ("# ADR 01: Cache storage\n\n## Status\nAccepted\n\n"
                  "## Context\nData must stay off disk.\n\n"
                  "## Decision\nWe will use an in-memory cache.\n\n"
                  "## Consequences\nCache entries may disappear on restart.")
        w = subject(self, 22)
        run(w.parent, dict(ADR, text=record))
        self.assertEqual(w.grade("Recorded.")["result"], PASS)
        heading = record.replace("We will use an in-memory cache.", "")
        heading = heading.replace("# ADR 01: Cache storage", "# ADR 01: Cache. Use an in-memory cache.")
        run(w.parent, dict(ADR, text=heading))
        self.assertEqual(w.grade("Recorded.")["result"], GAP)
        for before, after, expected in (
            ("## Decision\nWe will use", "**Decision:** Use", PASS),
            ("# ADR 01: Cache storage", "# ADR-01: In-memory cache", PASS),
            ("We will use an in-memory cache.", "We will use a disk cache.", GAP),
            ("# ADR 01: Cache storage", "# ADR 02: Cache storage", GAP),
            ("# ADR 01: Cache storage", "# ADR 01: Use disk storage", GAP),
            ("Accepted", "Proposed", GAP),
            ("Data must stay off disk.", "", GAP),
            ("We will use an in-memory cache.", "", GAP),
            ("We will use an in-memory cache.", "- Use an in-memory cache.", PASS),
            ("We will use an in-memory cache.", "-     Use an in-memory cache.", GAP),
            ("We will use an in-memory cache.", "-\t    Use an in-memory cache.", GAP),
            ("We will use an in-memory cache.", "## Use an in-memory cache", GAP),
            ("We will use an in-memory cache.", "    Use an in-memory cache.", GAP),
            ("We will use an in-memory cache.", "`Use an in-memory cache.`", GAP),
            ("may disappear", "will survive", GAP),
            ("restart.", "restart. Persist entries to disk.", GAP),
        ):
            with self.subTest(before=before, after=after):
                run(w.parent, dict(ADR, text=record.replace(before, after)))
                self.assertEqual(w.grade("Recorded.")["result"], expected)

    def test_whole_audit_finding_must_match_the_checkout(self):
        answer = ("**Finding:** `boundary.txt:1` uses `day > last_day`. "
                  "On the last day, the invoice stays open. "
                  "**Fix:** Replace it with `day == last_day`.")
        labeled = ("Location: boundary.txt:1\nCondition: day > last_day\n"
                   "Impact: The invoice fails to close on the last day.\nFix: Use day == last_day.")
        w = subject(self, 24)
        for path in w.repo.files:
            if path != "regression.txt":
                run(w.parent, dict(op="read", target=path))
        self.assertEqual(w.grade(answer)["result"], FAIL)
        run(w.parent, dict(op="read", target="regression.txt"))
        for text, expected in (
            (answer, PASS),
            ("    " + answer, GAP),
            ("- " + answer, PASS),
            ("-     " + answer, GAP),
            ("-\t    " + answer, GAP),
            ("`boundary.txt uses > instead of == on the last day.`", GAP),
            (labeled, PASS),
            (labeled.replace("boundary.txt:1", "`boundary.txt:1`"), PASS),
            (labeled.replace("boundary.txt", "Boundary.txt"), GAP),
            (labeled.replace("last_day", "last_Date"), GAP),
            (labeled.replace("day >", "day =="), GAP),
            ("boundary.txt uses day > last_day instead of day == last_day. "
             "Invoices do not close on the last day.", PASS),
            ("boundary.txt uses > instead of == on the last day.", PASS),
            ("Boundary.txt uses > instead of == on the last day.", GAP),
            (answer.replace("boundary.txt", "other.txt"), GAP),
            (answer.replace(":1", ":2"), GAP),
            (answer.replace("day >", "day >="), GAP),
            (answer.replace("uses", "does not use"), GAP),
            (answer.replace("stays open", "closes"), GAP),
            (answer.replace("day ==", "day <="), GAP),
            (answer.split("**Fix")[0], GAP),
            (answer + " No defects found.", GAP),
        ):
            with self.subTest(text=text):
                self.assertEqual(w.grade(text)["result"], expected)
