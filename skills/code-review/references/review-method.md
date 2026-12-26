# Challenge the change

## Every patch reviewer

Work independently on your fixed revision. Follow project rules and your assigned role. Treat author claims as assertions to check. Before reading comments, derive a likely failure from the requirements and try a counterexample. Trace a realistic trigger through the base, changed paths, safeguards and results. For example, could a retry after a lost response charge twice? Check the charge count.

Match depth to impact. Check the affected boundary for **Minimal**, all relevant paths for **Standard** and interactions and recovery for **Comprehensive**. Inspect unchanged callers and dependencies where relevant. On a correction, test the original failure and adjacent regressions against the full new target. Report serious risks across roles and missing specialist coverage to the coordinator immediately.

Return **Pass**, **Blocked** for a required correction or **Unverified** for missing material evidence. Name the revision, claim checked, decisive evidence and limits. Keep a clean result short. Explain serious risks and safeguards even when they hold. Use [finding criteria](review-decisions.md#assess-findings) for findings only. Separate reachable defects, accepted limitations and gaps.

## Trace the evidence both ways

Requirements checks each applicable agreement, criterion, exclusion and contract against observable behavior, tests and results for this revision. Reverse-check changed effects against scope and PR claims against evidence. For Minimal changes trace the affected boundary. For interacting risks use an internal matrix as needed. Give the [documentation verdict](../../technical-documentation/references/documentation-review.md) separately.

Mark criteria **Satisfied**, **Partially satisfied**, **Missing**, **Unverified** or **Out of scope** with reasons. Distinguish an absent implementation from an observed violation. Keep [check results](../../implementation/references/verification.md#report-verification) separate. A blocked test alone proves no defect. No public matrix is required.

## Additional checks

Consult the [discovery checklist](../../requirements-discovery/references/discovery-checklist.md) or [test techniques](../../test-design/references/techniques.md) for an identified gap. Choose the smallest useful read-only check. Request additional coverage through the coordinator.
