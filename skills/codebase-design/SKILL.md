---
name: codebase-design
description: Decide when a design document is required and coordinate independent pre-implementation design reviews. Plan module boundaries, interfaces, data ownership and dependencies. Leave code changes to implementation. Compare options against the existing code and identify consequential decisions. Advise on interfaces and testability. Route test strategy to test-design.
---

# Codebase design

Recommend a structure that satisfies the requested behavior and keeps likely changes local. Scale the analysis to the decision. A design discussion by itself authorizes no edits, implementation or publication.

For a vocabulary or interface seam lookup, consult [interfaces and test boundaries](references/interfaces.md) and return the relevant guidance directly. Skip the broader design process for a lookup.

## Understand the change

Check the user's decisions, requirements, applicable project guidance and accepted architecture decision records (ADRs). Trace a representative operation through actual callers, boundaries, state changes and tests. Identify what must stay true for existing callers and stored data. Distinguish observed facts from assumptions.

Before proposing a design for a new feature, a material requirements gap, complex interactions or a substantial behavioral risk, check whether discovery covers the current scope. Use `requirements-discovery` for missing coverage, including any required independent requirements review. Reuse valid results. If the skill is unavailable, flag missing evidence and hold decisions that depend on it.

Identify the specific friction or new constraint. Consider keeping the current structure. Introduce a boundary only when it isolates a concrete reason to change, clarifies ownership or makes a meaningful behavior observable.

## Choose a proportionate response

Classify **each decision** by reach, cost to reverse and constraints on future choices. Use the [decision guide](references/decision-levels.md) for mixed changes, uncertain impact or consequential choices.

| Level | Typical impact | Response |
| --- | --- | --- |
| 1 · Local | Reversible internal detail with unchanged contracts | Follow the existing convention. No design ceremony. |
| 2 · Structural | Responsibilities or dependency direction shift across internal units, with a practical rollback | Compare viable approaches, choose one and briefly explain the trade-off in the current work. |
| 3 · Consequential | A lasting commitment, material user impact or costly reversal | Compare credible alternatives and check what has already been decided before proceeding. |

For levels 2 and 3, compare options against the same scenarios and constraints. Explain which responsibilities move, who owns data and failure recovery, and what callers must know. Use existing tests or propose checks at observable boundaries. Address compatibility, resource limits, access, privacy and operational cost where they distinguish the options.

If a provider claim, resource limit or compatibility assumption could change the choice, use `investigation` to test it against the same workload and constraints. Carry the evidence and its limits into the comparison. Keep research recommendations distinct from accepted decisions.

## Check the design before implementation

When planning verification for a design, use `test-design` to choose checks. Include the fixed verification plan in independent Test review when Comprehensive so the same assessment can cover both. A test plan alone does not require a design document.

For levels 2 and 3, apply the [design review criteria](references/design-review.md) before implementation. When a proposal is required, complete independent review before seeking final agreement on open choices. Clarify missing requirements early.

## Respect agreements and scope

- Resolve routine design choices autonomously. For level 3, apply an existing agreement within its scope. Point to the decision and avoid a second approval or duplicate ADR.
- For an open level 3 choice, explain the recommendation, trade-off and consequence of deferring. Use `requirements-discovery` for that question alone, one decision at a time. If unavailable, ask directly. If the user requested advice only without questions, label the recommendation provisional. Hold dependent work until settled and continue independent work already requested.
- Once a new level 3 decision is agreed, normally use the [ADR guidance](../technical-documentation/references/decision-records.md) to record it within the authorized work. For discussion only, suggest the record in the reply. Keep pending proposals separate from accepted decisions.
- Identify affected [architecture and design documentation](../technical-documentation/references/architecture-and-design.md), migration steps and verification. Keep the current structure and rationale understandable from the checkout alone. Continue with `implementation` only when the user requested code changes. A design recommendation alone authorizes no edits.
