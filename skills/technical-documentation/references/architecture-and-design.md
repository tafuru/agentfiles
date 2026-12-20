# Explain structure, behavior and decisions

Choose the smallest useful view. Reuse existing pages and the project's diagram conventions.

- **Architecture** shows the system boundary, major components, trust boundaries, ownership, interfaces and dependency direction. Trace a representative operation and explain constraints shaping the structure. Use the [architecture template](../assets/architecture.md) if needed.
- **Design** follows a feature through its collaborators. Show where decisions occur, who owns state, when effects become durable and how cancellation or failure restores invariants. Link to the contract. Use the [design template](../assets/design.md) if needed.
- **Architecture decision records** preserve why a consequential choice was made. Capture context, considered alternatives, trade-offs, the accepted choice and its consequences. Follow the project's ADR process and naming. Keep proposals distinct from accepted decisions. When a new decision replaces one, preserve the original reasoning and mark the relationship using the project's supersession convention.

Use the impact assessment from `codebase-design` for an open design choice. Reuse applicable decisions and avoid recording routine implementation details as ADRs. Check the current structure against callers, data owners and failure paths. Keep diagrams, prose and decision links consistent. A diagram should have enough surrounding text to explain its key relationships.
