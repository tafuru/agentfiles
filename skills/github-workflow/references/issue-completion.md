# Decide what is complete

Use the latest agreed issue text. For each criterion identify the expected outcome, the observed evidence, and whether it is met, unmet or unverified. Keep negative or missing results visible. Passing CI, merging a PR and finishing all child tasks are each insufficient by themselves.

## Before opening or merging a PR

- Use a neutral reference such as `Refs #42` when closure is outside scope, the change is partial, a required device check is pending or the issue should remain open. Identify what is left and where it will be verified.
- Use `Closes #42` when the approved scope includes closure, evidence establishes the entire outcome, and merging into the default branch is the last step. If verification requires the merged or released build, keep a neutral reference and evaluate it afterward.
- For a finished child and unfinished parent, use `Closes #43` and `Refs #42` respectively, subject to those same checks. Qualify references across repositories and confirm visibility before disclosing links.

## Check automatic closure

Verify the destination repository's actual default branch and [automatic closing settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/managing-auto-closing-issues). Inspect the full messages of all commits that will land for [closing keywords](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue). A neutral reference does not cancel a separate closing link.

- **PR.** Check Development links, [branch associations](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-a-branch-for-an-issue), the PR body, the planned squash subject and body and, where available, [closingIssuesReferences](https://cli.github.com/manual/gh_pr_view). Closing keywords in a PR description apply to the default branch. Avoid relying on automatic closure for other destinations. Before updating a PR branch, check if the new revision could merge automatically. If so, hold delivery when it could close an unfinished or out-of-scope issue.
- **Queue.** Before entry and before changing a queued PR, check all text that the server may include in the squash message, including the title, description and any commit messages selected by its configuration. The PR's own links can close issues independently. Recheck the actual results after delivery.
- **Direct push to the default branch.** Check the entire outgoing range, including earlier commits and merged history. Hold the push if it could close an unfinished issue or trigger an unexpected or unauthorized closure. Resolve any material uncertainty about closure before pushing. Preserve history. A push request alone does not authorize rewriting commit messages.

## Check for indirect merges

When a push or PR merge would add existing commits to the default branch, compare the newly reachable commit IDs with other open PR heads targeting that branch. Include forks and additional result pages where relevant. A matching head may cause an [indirect merge](https://docs.github.com/en/pull-requests/reference/pull-request-merges#indirect-merges). Compare actual ancestry, since matching file contents alone do not establish reachability.

Check those PRs' delivery scope, required reviews and closing links before proceeding. Hold the operation if it could merge unapproved work or close an unfinished or out-of-scope issue. Report unresolved material uncertainty. After delivery, verify actual PR and issue states.

## After delivery or on an issue-only request

Verify the resulting issue state directly. For non-code outcomes such as investigations, check the agreed evidence and decision without requiring a PR. Within scope, check only criteria supported by evidence and leave unresolved items open. Do not change criteria just to make the work appear complete.

Evaluate parent and child issues separately. Check the parent's end-to-end requirements even when every child is closed. If an issue was closed unexpectedly, report the discrepancy. Correct it only within authorization. Verify changes by reading back the actual checklist and state. Report the link, completed outcomes and any specific outstanding evidence.
