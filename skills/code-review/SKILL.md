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

Use [reviewer roles](references/reviewers.md) to select the applicable roles. For every nonempty review, assign **Requirements** and **Engineering** to separate fresh agents. Add **Security**, **Performance** and **Test** independently when their risks apply. A change to durable user data warrants Security and Test. Record a short reason for each extra role.

Apply the [dispatch settings](references/reviewers.md#dispatch-settings) when spawning each reviewer. Keep role selection and reasoning effort separate.

Give each reviewer the same fixed target, relevant source materials, its own brief and any objective verification evidence. Start clean contexts without the implementer's conversation, reasoning, self-assessment, suspected defects or other reviews. Extract only the user's actual requirements and constraints from the conversation. Reviewers inspect evidence directly, work read-only and return findings to the coordinator. They must not delegate another review.

Run roles in parallel where possible, using fresh contexts in successive batches if needed. If new evidence reveals another risk, add that role before concluding. If a role cannot run independently, name the gap, perform useful checks directly and label them as self-review. Never count self-review as independent coverage.

Include the [documentation gate](../technical-documentation/references/documentation-review.md) in the Requirements brief even when the diff contains no prose. Supply relevant current documents alongside the selected patch. Require a verdict with evidence for the same revision and include it in the review result. Hold merge for a blocked or materially unverified gate. Keep unrelated historical issues and style suggestions separate.

For a disputed claim or suspected regression, use `investigation` only for the disputed fact within the fixed review scope. Keep checks read-only and respect each reviewer’s delegation limits. Separate measured effects from risks that still need a test.

## Resolve and report

Verify findings against the fixed target, including contrary evidence. Consolidate overlapping reports, keep role attribution and resolve disagreements from the code or a focused check. State any remaining uncertainty. Prioritize by observed impact rather than votes.

Lead with actionable findings in descending severity. Give the location, triggering conditions, expected and actual behavior, impact and a focused correction or verification. Distinguish blockers, other defects and optional suggestions. Separate pre-existing issues from regressions.

If no issues are substantiated, say so within the reviewed scope. Briefly identify the target, completed roles, evidence, checks not run and unresolved risks. An incomplete review cannot establish readiness.

Confirm the target still matches before reporting completion. After requested fixes, rerun relevant checks and repeat independent review on the updated scope. Reuse a result only when the target, relevant context, requirements, role coverage and evidence still match. A review verdict alone never authorizes a merge.
