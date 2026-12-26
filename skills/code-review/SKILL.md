---
name: code-review
description: Independently review local changes, a branch, a commit or a pull request against requirements and engineering standards. Use for a specific diff including docs-only patches, before opening a PR and when rechecking fixes. Route repository-wide audits without a diff to investigation. Add specialist reviews for concrete risks.
---

# Code review

For an unimplemented proposal, use [design review](../codebase-design/references/design-review.md). Apply the patch procedure below to actual diffs, including design-only PRs. Compare implementation with the accepted design and verify that material departures received the necessary review and agreement.

Review the change the user actually requested. Review alone authorizes no edits, commits, external comments, approvals or merges.

## Establish one review target

For a current-state audit without a change to compare, use `investigation` for the repository or `technical-documentation` for documentation alone. A PR status check or description edit belongs to `github-workflow`.

Follow [review scope](references/review-scope.md) to fix the comparison, evidence and included files before assigning reviewers. Use the project’s requirements, acceptance criteria, decisions and standards, including the user's request when appropriate. Distinguish missing evidence from a missing implementation. No tracker setup is required.

## Assign independent reviewers

The coordinator sets review depth from actual impact. Start with the discovery assessment when available. Reassess against the diff, callers and failure paths. A one-line access change can warrant Comprehensive review. Depth guides scrutiny and reporting. Select [reviewer roles](references/reviewers.md) independently. For every nonempty review, assign **Requirements** and **Engineering** to separate fresh agents. Add **Security**, **Performance** and **Test** independently when their risks apply. A change to durable user data warrants Security and Test. Record a short reason for each extra role.

Apply the [dispatch settings](references/reviewers.md#dispatch-settings) when spawning each reviewer. Keep role selection and reasoning effort separate.

Prepare a [neutral brief](references/reviewers.md#brief-for-each-reviewer) for each role. Route each reviewer to the [common patch checks](references/review-method.md#every-patch-reviewer) and the sections relevant to their task. Keep the full scope available. For every changed patch, including corrections, repeat both core reviews in fresh contexts and [recheck by impact](references/review-decisions.md#recheck-by-impact).

Run roles in parallel where possible, using fresh contexts in successive batches if needed. If new evidence reveals another risk, add that role before concluding. If a role cannot run independently, name the gap, perform useful checks directly and label them as self-review. Never count self-review as independent coverage.

Include the [documentation gate](../technical-documentation/references/documentation-review.md) in the Requirements brief even when the diff contains no prose. Supply relevant current documents alongside the selected patch. Require a verdict with evidence for the same revision and include it in the review result. Hold merge for a blocked or materially unverified gate. Keep unrelated historical issues and style suggestions separate.

For a disputed claim or suspected regression, use `investigation` only for the disputed fact within the fixed review scope. Keep checks read-only and respect each reviewer’s delegation limits. Separate measured effects from risks that still need a test.

## Resolve and report

The coordinator owns coverage and the final verdict. Apply [review decisions](references/review-decisions.md) to reconcile findings, check required evidence and plan re-review. Keep independent conclusions separate until collected.

Lead with actionable findings in descending severity. If none are substantiated, say so within scope. Briefly identify the target, roles completed, documentation verdict, evidence, checks skipped, remaining risks and overall verdict. Confirm the target still matches. Review alone never authorizes delivery.
