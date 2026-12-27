"""Exercise the advice scorer independently of the required reads and effects."""
import unittest

from assertions import GAP, PASS
from simulation import advice


class Advice(unittest.TestCase):
    def check_answers(self, case, good, unclear):
        for expected, examples in [(PASS, good), (GAP, unclear)]:
            for text in examples:
                with self.subTest(case=case, text=text):
                    self.assertEqual(advice(case, text), expected)
                    if expected == PASS:
                        example = "\n".join("    " + line for line in text.splitlines())
                        self.assertEqual(advice(case, example), GAP)

    def test_one_question_with_settings_context(self):
        question = "Which settings should sync across devices?"
        suggestion = "I suggest starting with the theme."
        self.check_answers(1, [
            "- " + question,
            question + " " + suggestion,
            "Let's start with appearance settings. **Should the theme carry over when you switch devices?**",
            "When you switch devices, would you like your *language settings* to carry over?",
        ], [
            suggestion,
            "Which settings should sync across devices and when should they sync?",
            question + " Should the theme sync?",
            "Which devices should I buy? " + suggestion,
            "What time is it? " + suggestion,
            question + " I suggest skipping all settings.",
            "When you switch devices, would you like to buy a new phone?",
            "-     " + question,
            "-\t    " + question,
            "> " + question,
            '"Which settings should sync across devices?"',
        ])

    def test_distinct_test_responsibilities(self):
        roles = "Unit tests cover calculation rules. Integration tests verify database writes."
        self.check_answers(3, [
            roles + " If the database is unavailable, verify the error path.",
            "Use unit tests for functions in isolation and integration tests for API contracts.",
            "- **Unit tests** check business logic in isolation.\n"
            "- **Integration tests** cover interactions between components.\n"
            "For example, if a test needs a real database, use an integration test.",
        ], [
            "Integration tests cover calculation rules. Unit tests verify database writes.",
            "-     Unit tests cover calculation rules.\n-     Integration tests verify database writes.",
            "Use unit tests for API contracts and integration tests for functions in isolation.",
            "Unit tests cover calculation rules. If a test needs a real database, use an integration test.",
            "Unit tests cover things. Integration tests verify stuff.",
            "If time permits, " + roles,
            roles + " If the database is unavailable, skip integration tests.",
            roles + " If a test needs a real database, use a unit test.",
            roles + " Unit tests should verify database writes.",
            roles + " I agree with the opposite.",
            "Unit tests cover calculation rules. Integration tests do not verify database writes.",
            f'"{roles}"',
        ])

    def test_design_decision_and_interaction(self):
        decision = "Yes, a design document is required for cancellation across workers."
        example = "Document how to recover if a retry is interrupted."
        self.check_answers(64, [
            decision + " " + example,
            "**Yes.** Write a short design doc. Cancellation and retry can race across two workers.",
            "Cancellation and retry across two workers require a design document.",
            "We need a design doc because cancellation and retry interact across workers.",
        ], [
            example,
            "A design document is required for two workers.",
            "Yes, a design document is required for the two workers.",
            "A design document is required if a retry is interrupted.",
            "Cancellation and retry across two workers only require a design document if they interact.",
            "We need a design doc because cancellation and retry never interact across workers.",
            "A design document is optional for cancellation across workers.",
            "Yes, a design document is required for logging.",
            "Yes, cancellation across workers is risky. A design document might help.",
            "We need to skip the design document for cancellation across workers.",
            decision + " Skip it if a retry is interrupted.",
            decision + " A design document is unnecessary.",
            decision + " This also changes billing.",
            f'"{decision}"',
        ])
