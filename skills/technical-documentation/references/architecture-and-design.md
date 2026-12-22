# Explain structure, behavior and decisions

Choose the smallest useful view. Reuse existing pages and the project's diagram conventions.

- **Architecture** shows the system boundary, major components, trust boundaries, ownership, interfaces and dependency direction. Trace a representative operation and explain constraints shaping the structure. Use the [architecture template](../assets/architecture.md) if needed.
- **Design** follows a feature through its collaborators. Show where decisions occur, who owns state, when effects become durable and how cancellation or failure restores invariants. Link to the contract. Use the [design template](../assets/design.md) if needed.
- **[Architecture decision records](decision-records.md)** preserve the reasoning behind consequential choices. Link to the relevant decision when describing the current design.

Use the impact assessment from `codebase-design` for an open design choice. Reuse applicable decisions and avoid recording routine implementation details as ADRs. Check the current structure against callers, data owners and failure paths. Keep diagrams, prose and decision links consistent. A diagram should have enough surrounding text to explain its key relationships.

## Maintain a feature design

Use the [design review criteria](../../codebase-design/references/design-review.md) before implementation. Prefer the project's template and existing sections. Cover the overview, context, goals, non-goals, design and verification strategy. Consider each conditional topic in the [template](../assets/design.md) and omit irrelevant sections. Label hypotheses and use diagrams only where they clarify relationships. Keep task history, lengthy code listings and implementation logs out of the design.

Keep structural trade-offs here. For a consequential decision, summarize the outcome and link to the self-contained ADR for the full rationale. Link to the specification for guarantees and summarize relevant research with its limitations. The checkout must still explain the design without tracker access.

## Track the proposal separately from current behavior

Use a short status line unless the project has its own convention. Working states need no separate commits. Usually include the design with the implementation. A shared design can land first for a series of PRs.

| Status | Meaning |
| --- | --- |
| Draft | The proposal is being written or substantially revised. |
| In Review | Independent reviewers are assessing a fixed proposal. |
| Accepted | Review and required agreements are complete. During partial delivery, distinguish available behavior from pending scope. |
| Implemented | The whole accepted scope is implemented and verified. Describe the current design in present tense. |
| Rejected | The proposal was declined. Keep it separate from active guidance if retained. |

With the bundled template, keep the heading `Proposed design` through Draft, In Review and Accepted, including partial delivery. Once the full scope is verified, mark the design Implemented and rename the heading to `Design`.

When revising an implemented feature, leave its current description intact and label the proposal separately until delivery. Reopen a materially changed proposal as Draft. Reconcile the delivered sections in each implementation PR. Remove obsolete proposal text once the updated design is verified.
