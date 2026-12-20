# Write an actionable issue

Choose a title that describes a specific outcome or a symptom and its trigger. State who is affected, what is hard today and what becomes possible. For maintenance work, identify the concrete cost and the behavior that must survive the change.

## Minimum content

- **Goal.** Give enough context for a reader without access to the original discussion. A bug's impact and expected result can serve this purpose.
- **Acceptance criteria.** Give each independently verifiable outcome a checkbox. Describe the starting state, action and observable result. Include failure, compatibility or boundary cases that matter. Identify a device or environment only when it changes what counts as completion.

For example, "Add validation" leaves the expected outcome unclear. A stronger condition is "If a replacement file is invalid, reopening the collection still shows the original entries."

Keep execution steps and optional design ideas separate from acceptance criteria. Common build, style and review rules belong in project guidance. Use short, stable criterion IDs when several PRs need to refer to the same conditions.

## Choose a starting point

- [Feature, refactor or documentation](../assets/issue-change.md) — show the use case, expected behavior and any important exclusions. For refactoring, explain what becomes easier and how to detect regressions.
- [Bug](../assets/issue-bug.md) — provide the smallest reproduction, relevant environment, expected and actual outcomes, frequency and a regression check. Separate suspected causes from facts.
- [Investigation](../assets/issue-investigation.md) — state the decision, alternatives, comparison conditions and how evidence will inform the choice. Include what would constitute an inconclusive result and what to do next.

Follow the repository template if present. Strip template metadata, example checkboxes, prompts and unused sections from the submitted body. Preserve required declarations and answer them truthfully. Never attest to checks that did not run.

Use `requirements-discovery` when an unresolved user choice materially changes the goal or the definition of success. Keep unconfirmed assumptions distinct. If the request is to explore uncertainty, frame it as an investigation. Before publishing, check the goal and criteria yourself even when the form accepts incomplete text.
