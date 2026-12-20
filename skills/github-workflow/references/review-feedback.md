# Handle pull request feedback

## Establish the scope

Use this procedure when asked to assess or address feedback from a person or a bot. A request to judge a suggestion or draft a reply is read-only. A local fix stops before commit and push. Updating the PR does not by itself authorize replies or thread resolution.

When the user asks to handle feedback through resolution, assess each finding, deliver warranted fixes to the same PR, reply in the original threads and resolve only verified outcomes within the agreed scope. Respect narrower instructions and project rules about who may resolve a thread. Keep formal reviews, review requests and merges separate.

## Decide per finding

Check the repository, PR, base and head. Read review summaries, general comments and all relevant threads, including replies and outdated comments. Compare each finding with the original and current diff, applicable requirements and tests. Treat the review as evidence. An outdated line can still describe a live defect.

| Decision | Action |
| --- | --- |
| Fix | Identify the failure, impact and smallest correction. Group related fixes but track each thread separately. |
| Already fixed | Locate the current change and verification. Skip duplicate edits. |
| Keep the current behavior | Explain the requirement, evidence or trade-off. Separate optional improvements from defects. Leave disagreements open. |
| Needs clarification | Identify the missing evidence or decision, ask a focused question and leave that thread open. Continue independent work. |

## Assess the latest review

Read both the summary and the individual findings for the current revision. Separate the recommendation from the formal review state.

- **Approved.** Verify that GitHub counts the approval on this revision. Continue normal checks.
- **Changes recommended.** Evaluate each finding and fix confirmed issues within scope.
- **Needs a closer look.** Independently check the uncertainty against the requirements, tests and observed behavior. Explain what remains untested and whether it matters. Hold for material gaps even with zero open threads.

For other labels, assess the underlying evidence. If formal approval is missing, follow the [approval policy](merge-policy.md#handle-missing-approval) for merge decisions.

## Verify the correction

Use `technical-documentation` for repository prose and `implementation` for logic or tests. Rerun affected checks and obtain an independent `code-review` of the updated patch. For a hosted title or description correction alone, follow [PR writing](pull-request-writing.md) and verify the affected metadata.

For authorized delivery, follow [PR management](pull-request-management.md). Verify the pushed head, full diff, PR description and relevant checks on GitHub before claiming a fix. If a check fails or the revision changes, reassess affected findings and keep unverified threads open.

## Reply and resolve

1. Before each write, recheck the current head, thread, latest replies and permissions. Reassess new evidence. Skip resolved threads and avoid duplicate answers.
2. When authorized, reply in the original thread. State the decision and reason. For a fix, cite the published commit or changed location and the verification result. Mention remaining limits. Respond to general feedback in its original context when possible. Only review threads can be resolved.
3. Verify the saved reply. Resolve only when authorized, every concern in that thread is addressed, the evidence still applies and no decision or reviewer follow-up is pending. A reply alone is insufficient. Leave failed, disputed and partially addressed threads open.
4. Before resolving, check whether clearing the thread could unblock auto-merge or a queued merge, even without a push. If so, check [merge authorization, conditions and issue closures](merge-policy.md#check-the-target-and-gates) for the current head. Leave the thread open and report any unsafe, unauthorized or uncertain effect.
5. Read back the thread state. After an uncertain response, check for an existing reply or resolution before retrying. Report the PR link, verified revision, decisions, replies, resolved threads and outstanding blockers.

## Follow up after resolution

Re-read the current head, requests and reviews after delivery or resolution. Check whether a new review actually started. [Copilot cannot see replies](https://docs.github.com/en/copilot/how-tos/copilot-on-github/use-copilot-agents/copilot-code-review). Put relevant evidence in the PR description or repository when authorized.

When a fresh review is in scope, follow any pending request for the current revision. If none is pending, request one only when authorized and needed. Verify the reviewer and revision, then assess the result. If the same concern returns, compare the evidence and report what remains. Never repeat requests just to obtain approval.
