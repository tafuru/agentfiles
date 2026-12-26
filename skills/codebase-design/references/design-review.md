# Review a design before implementation

## Decide whether to write a design

Apply the [decision levels](decision-levels.md) to the behavior and constraints, regardless of patch size. Require a design for a level 3 change with implementation design work. A policy or technology decision alone can go straight to the ADR process.

At level 2, require a design if any of these conditions apply.

- Several components must agree on new responsibilities or data ownership.
- State transitions, cancellation or recovery have interacting constraints.
- Viable approaches differ materially in extensibility or performance.
- Multiple PRs must preserve one design across delivery stages.

Keep local changes and simpler structural work lightweight. An internal extraction under an unchanged contract usually needs only a brief rationale. Reuse an adequate accepted or implemented design within its scope. Check that the required reviews and agreements still cover the work. Correcting prose or documenting existing behavior alone needs only the normal patch review before publication.

## Review the proposal

Use the [design guide](../../technical-documentation/references/architecture-and-design.md). Keep discussion read-only. For authorized work, draft or update the smallest useful section. Keep the current behavior visible. Move the proposal from Draft to In Review when it is specific enough to assess.

Use the [reviewer roles and dispatch settings](../../code-review/references/reviewers.md#dispatch-settings) for a design review, even without a code diff. Give each fresh agent a [design brief](../../code-review/references/reviewers.md#brief-for-each-reviewer) with the same fixed proposal, requirements, applicable decisions, relevant code and evidence. Omit the author's conversation and preferred verdict. Require independent, read-only findings without further delegation. Use the same specialist triggers and fallback rules as for patches.

- Requirements checks scope, omissions, contradictions and verifiable acceptance criteria against the proposed behavior.
- Engineering challenges the need for the change. Compare simpler alternatives and trace ownership, dependencies, feasibility, failure and rollback against real constraints.
- Add Security for trust or privacy risks, Performance for resource or scaling risks and Test for verification risks. Apply all relevant roles, including Security and Test for durable user data.

Ask each reviewer for Pass, Blocked or Unverified with evidence. Judge feasibility and the verification plan at this stage. A missing future implementation alone is no defect.

## Accept or revise

The coordinator checks findings against evidence and records why any disputed finding was dismissed. Resolve material gaps with focused investigation. Return revisions to Draft and repeat affected independent reviews on substantive changes. Reuse unaffected evidence only while its assumptions hold.

Hold dependent work for missing reviews, unresolved blockers, material uncertainty or open questions that affect implementation. After review, the coordinator may accept level 2. Obtain explicit user agreement on each open level 3 trade-off before acceptance. Reuse applicable agreements and follow the [ADR rules](../../technical-documentation/references/decision-records.md) for consequential decisions. Reassess a choice that changes the reviewed design.

When a design is required, new scope must reach Accepted before implementation. Reuse an Implemented design within its verified scope without reopening approval. If the work exceeds that scope, review the revised proposal and obtain any missing agreement before proceeding. An explicitly declined proposal is Rejected. Acceptance grants no additional permissions. Review the eventual patch independently, including any design-only PR.
