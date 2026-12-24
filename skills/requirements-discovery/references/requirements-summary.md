# Summarize the agreed requirements

Use the conversation language for the recap. Preserve names, negations, numbers and the difference between requirements and recommendations. Hand these facts to `github-workflow` when the user requests an issue.

Choose only the sections that help the next reader.

- **Goal and context** — Describe the person affected, the current limitation, and the intended outcome.
- **Agreed scope** — Record confirmed behavior and explicit exclusions. Silence does not establish a non-goal.
- **Acceptance criteria** — Use observable outcomes with enough initial state to distinguish success from a plausible failure. Include relevant failure or recovery behavior.
- **Verification** — Connect each risky outcome to a proposed test or manual check. Distinguish proposed checks from completed verification.
- **Open decisions** — Separate questions, assumptions, and recommendations from agreements. Say what each unresolved choice blocks.
- **Follow-up** — Flag a design decision worth recording, a document to update, or a suggested split into independently verifiable issues only when useful. State dependencies without creating additional work items.

## Carry decisions forward

Keep the recap concise. Omit the full checklist and empty categories. During consultation, identify destinations without writing or publishing anything.

- Give the issue the goal, scope, acceptance criteria, material exceptions, relevant assumptions and unresolved decisions. Explain exclusions likely to surprise readers.
- Record lasting behavior, exceptions, compatibility guarantees, quality criteria and enduring constraints in the [canonical repository section](../../technical-documentation/references/documentation-strategy.md). Link to it from related documents. An assumption needs confirmation before it becomes a guarantee.
- Apply the existing [design criteria](../../codebase-design/references/design-review.md) and [ADR guidance](../../technical-documentation/references/decision-records.md). A design explains constraints, alternatives and recovery. An ADR preserves a consequential choice and its rationale.
- Carry observable outcomes into tests where feasible. Keep proposed verification separate from observed results.

## Example acceptance criterion

Given an existing entry and an unrelated entry, when the user cancels a replacement, both entries retain their original content after reopening the collection.

A reviewer can check the saved result even if the interface looked correct immediately after cancellation.
