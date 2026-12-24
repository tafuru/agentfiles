---
name: implementation
description: Implement features, fix bugs, refactor code, or add tests. Select verification and test-first work by risk. Use for requested code changes, including TDD. Skip design-only discussions, reviews and prose-only edits.
---

# Implementation

Deliver the requested behavior with evidence that it works. Prioritize correctness and safety, then project conventions and accepted decisions, simplicity and readability, testability and maintenance, and finally reuse and extensibility.

## Establish the scope

Check the request, relevant issue or spec, project guidance, existing decisions, callers and tests. Inspect the working tree and preserve unrelated changes. Identify the observable outcome and the failure that matters most. Reuse a suitable implementation before introducing another one.

Choose routine implementation details and test boundaries independently. For new features, material gaps, complex interactions or substantial behavioral risks, use `requirements-discovery` before design when available. Reuse completed discovery that still covers the change. For structural or consequential changes or unclear boundaries, use `codebase-design` and its [design review criteria](../codebase-design/references/design-review.md). Before dependent edits, confirm any required design is accepted and still covers the work. An implemented design within scope also suffices. Hold dependent work if required review evidence is missing. If a skill is unavailable, apply project guidance and ask only about consequential unresolved choices. Keep working on independent parts of the request.

Before editing, assess [documentation impact](../technical-documentation/references/documentation-strategy.md). Locate the current contract, affected guides and decisions. Include required updates with the implementation in the same PR. Use `technical-documentation` for the writing. Route prose-only changes there directly. Respect explicit limits on edits and report required work outside scope.

## Choose evidence before editing

Use the [testing strategy](references/testing-strategy.md) for the affected behaviors. When adding or changing business rules, persistence, migrations or public contracts, start with a failing test. For tests of existing behavior alone, verify the expected outcome independently and leave production code untouched. For a defect, reproduce it first, preferably in a regression test. For a refactor, establish a passing baseline for behavior that must stay unchanged. For a visual adjustment, inspect the rendered result.

Follow the [test-first cycle](references/test-driven-development.md) for test-first work. If a necessary check cannot run, explain the limitation, gather the closest useful evidence and keep the missing result explicit. Never claim a test failed or passed without observing it.

For unexplained, intermittent or recurring failures, use `investigation` to isolate the cause before applying a fix. Include root cause analysis for serious or systemic incidents. Handle straightforward fixes with an established cause here. After a failed fix, reassess the explanation before trying another.

## Implement in small changes

Keep changes focused. Fix the cause of a defect. Do not relax expectations, suppress diagnostics, or add speculative abstractions to get a green result. Read only the guidance relevant to the change.

- [Coding principles](references/coding-principles.md) for reuse, types, dependencies and performance.
- [Error handling](references/error-handling.md) for retries, partial effects and recovery.
- [Security](references/security.md) for external input, permissions, credentials, sensitive logs and trust boundaries.
- [Privacy](references/privacy.md) for changes to data collection, storage, sharing, retention or deletion.
- [Compatibility and migration](references/compatibility.md) for changes to persisted formats, public contracts or supported versions.
- [Concurrency](references/concurrency.md) for overlapping operations, cancellation and resource lifetime.

## Handle departures from the design

Check whether the implementation or the design needs correction. Keep local details within the agreed boundaries autonomous. For changed responsibilities or state handling, update the design and repeat affected independent reviews before proceeding. For a new consequential choice, stop dependent work, revisit the design, obtain any missing agreement and address the ADR. Resume once the revised design passes the applicable acceptance checks.

## Verify and report

Check the [documentation gate](../technical-documentation/references/documentation-review.md) against the actual outcome, including affected pages outside the patch. If no update is needed, identify why. Separate unrelated findings from changes required before merge.

Follow [verification](references/verification.md) to inspect the final diff and run checks proportionate to the change. Report what changed, the evidence and remaining risks. Respect any independent review requirement. Implementation alone does not authorize a commit, push, publication or merge.
