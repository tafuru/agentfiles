# Documentation gate

Evaluate the exact change under review. Start from changed behavior, decisions and entry points, including changes with no documentation diff. Use the [impact criteria](documentation-strategy.md) to identify affected texts. For broader review triggers see [maintenance](maintenance.md).

## Verify the evidence

1. Match each material outcome and constraint to a repository section and the evidence for it. Check changed paths, examples, defaults, failure cases, compatibility and recovery against the target revision. Resolve conflicting evidence explicitly.
2. Read the affected pages as if the issue tracker, PR, chat and Git history were absent. Can a new reader reconstruct the contract and important decisions? For an [ADR](decision-records.md), verify the decision status, preserved rationale and any replacement links. Check that readers can find the relevant pages from their entry points.
3. Check that agreed exceptions and quality criteria, including changes during implementation, survive in the canonical section. Link to that section from related pages to avoid conflicting copies. Inspect related instructions for obsolete statements, inconsistent terms and translations that change meaning. Follow affected links, including anchors, relative paths and renamed targets. Check rendered output where presentation affects use.
4. Check prerequisites and expected results. Run relevant examples and commands in an appropriate isolated environment when safe and authorized. Use synthetic data. For unavailable, destructive or external steps, use safe evidence and state what remains unverified.

## Check the design against delivery

Include affected pages outside the diff. Trace the specification to tests and behavior, then check ownership, interfaces, data flow and recovery against the [design and its status](architecture-and-design.md). Verify architectural boundaries, ADR coverage and any cited research claims. Check material departures for independent re-review and renewed agreement where necessary. Investigate discrepancies before changing either side.

Keep partial delivery Accepted with explicit limits. Require Implemented and an accurate current description once the entire design is delivered and verified. Hold PR creation and resubmission for missing required updates, material contradictions or missing material evidence. If the only gap is [PR-only evidence](../../github-workflow/references/pull-request-management.md#collect-pr-only-evidence-on-a-draft), apply that procedure and keep the gate Unverified until reassessed. Report unrelated findings separately.

## Report the verdict

Give a short conclusion for the reviewed revision with the affected outcome and relevant path or evidence. In independent code review the Requirements reviewer owns this check. A separate reviewer or report file is unnecessary.

- **Pass** when the checkout covers the change accurately, or when no update is needed and the evidence explains why.
- **Blocked** for a missing required update, external-only requirement, misleading translation, material contradiction or unusable essential procedure. Identify the precise missing fact or correction and how to verify it.
- **Unverified** when the evidence cannot establish a material requirement. Name the missing check. Hold merge until the gap is resolved.

Style preferences are suggestions. Report unrelated pre-existing defects separately. A cosmetic issue or an unavailable optional check alone need not prevent a pass. Recheck affected evidence and repeat required independent review after corrections. A pass covers documentation only.
