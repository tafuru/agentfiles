# Challenge the change

## Independent first judgments

The coordinator extracts agreed requirements and constraints. Omit conversation history, private reasoning, author ratings, suspected defects, prior judgments and desired outcomes from initial briefs. Treat PR claims as assertions to check. Keep reviewers' working notes private.

1. Where practical, derive expected behavior and a likely failure from the sources before reading the patch. Inspect the implementation, then tests and actual results. Form a provisional assessment before reading existing comments.
2. When severe consequences and likely bias warrant it, stage the brief. Collect expected scenarios from requirements alone before releasing the fixed patch and evidence. Reserve an extra fresh challenge for serious risks with a remaining independence or coverage concern.
3. For a targeted resolution check, supply the original finding only for that check. Keep the full patch assessment independent.

## Try a counterexample in each role

Pick a material claim. Identify what must be true for it to hold. Trace a realistic input or sequence that could break that assumption. Check supporting and contrary evidence in the base, changed paths, safeguards, tests and current observations. Distinguish a reachable regression, an agreed limitation and an evidence gap. A sound change can have zero findings.

For example, a retry after a lost response could double a charge. Check whether the same key survives restart, where duplicates are rejected and whether tests observe the actual charge count. A retry test that checks only the final success message leaves that question open.

Use the [discovery checklist](../../requirements-discovery/references/discovery-checklist.md) and [test techniques](../../test-design/references/techniques.md) selectively. Consider invalid states, concurrent operations, interrupted persistence, recovery, compatibility, dependency failures, resource limits and trust boundaries as applicable. Choose the smallest useful check. Stay within read-only authority.

## Trace the evidence both ways

Requirements owns the trace. Each role independently checks its own claims. The coordinator compares coverage after collecting the reports.

- Forward, follow each applicable agreement, issue criterion, specification, project rule, public contract or accepted decision through relevant design, implementation and effects, test or manual check, observed result for this revision and verdict. Separate intended behavior from observations.
- In reverse, account for changed behaviors and side effects against accepted scope. Check test expectations against authoritative requirements and PR claims against current evidence. Flag material conflicts.

For **Minimal** local changes trace the affected boundary in both directions. For **Standard** changes cover every criterion and reverse-check the diff. For **Comprehensive** changes with severe or interacting risks, default to an internal matrix including critical paths, side effects and combined failures.

Mark criteria **Satisfied**, **Partially satisfied**, **Missing**, **Unverified** or **Out of scope** with a reason. For partial or missing behavior, distinguish an observed violation from an absent implementation. Use Unverified for insufficient evidence. Preserve [check results](../../implementation/references/verification.md#report-verification) separately. An expected rejection can pass its test. A blocked test alone proves no defect.

No new identifiers, files or public matrix are required. Keep durable requirements in the repository and summarize material evidence and gaps in PR Verification.
