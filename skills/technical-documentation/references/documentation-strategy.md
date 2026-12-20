# Decide what belongs in the checkout

For each changed outcome, ask what a maintainer would need if the project moved tomorrow without issues, PRs, conversations or commit history. Locate the canonical section for that knowledge. A README paragraph can be sufficient.

| Change | Action in the same PR |
| --- | --- |
| New capability, changed behavior, constraint or exception | Record the contract, including meaningful failure and recovery behavior. Update affected user tasks and examples. |
| Reusable investigation | Consider a [research report](research-reports.md) for costly comparisons or findings likely to matter again. Keep the decision and current guarantees independently understandable. |
| Consequential decision | Retain the decision, reason and trade-offs locally. Check existing ADRs and use the project's decision process. |
| Ownership, dependencies or control flow change | Correct affected architecture and design descriptions, diagrams and instructions. |
| Fix restores an already documented guarantee | Check that the guarantee and examples still apply. A regression test may be the only addition needed. |
| Internal rename or local cleanup | Check references. Skip prose changes if the contract, instructions and documented structure remain accurate. |

During discovery, identify what must persist and its likely home. During implementation, check the existing text against the agreed change and deliver necessary updates with the code. If an explicit scope restriction excludes required edits, report the gap before delivery.

Issues track intent, scope and acceptance. PRs explain the resulting change and evidence. Keep the current rule in the repository and link to it from related pages. Links to external discussions are optional background. Never expose private context to make a public page self-contained.

For example, an issue may track adding duplicate detection. The specification should explain how identity is determined, what happens on a match and whether existing data changes. A later reader should be able to answer all three without opening the issue.
