# Publish and update a pull request

## Identify the delivery

For dependent changes, follow [stacked pull requests](stacked-pull-requests.md). Apply this guide to each layer and check which other PRs a branch update could affect.

Confirm the base and head repositories, branches, current commit IDs and intended issue scope. Before creating a PR, check for an existing PR for that exact comparison, including forks. Reuse it for the same work when authorized. Follow [PR writing](pull-request-writing.md) for the title and body and [issue completion](issue-completion.md) for closing links.

Editing the hosted title or description alone requires checking the current diff but no repository changes, new independent review, commit or push. Preserve fields outside the request. Before changing text on a queued or auto-merging PR, check the effect on the [squash message](merge-policy.md) and issue closure. Hold unsafe changes and report the conflict without changing delivery settings.

## Check the patch before delivery

Before opening a PR, including a Draft, or sending a revised patch, inspect the full diff against the current base. Run applicable checks and use `code-review` for every nonempty patch, including documentation-only changes. Reuse results when the target, requirements, relevant context, verification evidence and reviewer coverage still match.

Resolve blocking findings within scope and repeat affected checks and independent review after fixes. Report remaining blockers or missing required review and hold the affected submission. Use `git-workflow` for authorized pushes. When that workflow requests these checks, return the result without starting another push.

### Collect PR-only evidence on a Draft

If the sole reason for **Unverified** is a material check that can run only after publication and can run on a Draft, an authorized Draft may collect that evidence. Complete every required independent review and all available checks first. Require agreement on what remains unverified, why no local check suffices and what result would establish it. Hold for any blocker, missing review, other gap or stricter project rule.

Limit publication to opening or updating the authorized Draft and any necessary branch push. Verify that no affected PR can deliver the revision automatically. Never convert an existing Ready PR or change delivery settings under this provision. Describe the missing evidence in the PR. Keep the verdict Unverified and the PR in Draft until the check runs on the intended revision. Reconcile the result with affected reviewers, including Requirements for the documentation gate. Require an overall patch Pass before Ready or merge. After a fix, repeat the normal checks and independent reviews.

## Publish within scope

A text draft stays in the conversation unless another destination is requested. For a new GitHub PR, follow explicit instructions first. Default to Draft unless the user or their standing instructions request Ready when merge checks pass. Honor explicit requests to stay in Draft. If a required Draft is unavailable, report the limitation and provide the text.

### When to mark a PR ready

Before opening a PR as Ready or marking a Draft ready, confirm the proposed behavior is settled, the full diff matches the body, and reviewers have enough evidence, a clear focus and explicit limitations. Disclose pending CI and remaining merge conditions before changing state. Only mark an existing Draft ready when authorized. A status check, assessment or unrelated edit leaves it in Draft.

For both new and existing PRs, evaluate [merge checks](merge-policy.md#check-the-target-and-gates) at the stage when they can run. Exclude the Draft flag itself. GitHub [automatically requests code owner reviews](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) when a PR becomes ready. If required approvals depend on that notification, recheck and report them after Ready along with any Ready-only checks. Verify queue-only checks after authorized queue entry. Preserve all merge requirements. Marking Ready grants no permission to enqueue, enable auto-merge or merge.

When the user wants a new PR ready as soon as checks pass, choose its initial state as follows.

- **Open as Ready** when every applicable pre-publication check is verifiable and passes. Verify the base, head, full diff, title, body, issue effects, repository rules, reviews and tests. A green CI run alone is insufficient.
- **Open as Draft** if publication checks pass but evidence needed before Ready is missing, uncertain or requires an open PR. Follow pending checks until they finish or a blocker is clear. Recheck the hosted revision, reviews, text, closing links and applicable checks before marking it Ready. Keep it in Draft and report failed checks or stale evidence.

### Self-assignment

When the user or their standing instructions request self-assignment, add the authenticated user's login as an assignee on each new PR, including Drafts. Respect explicit assignee choices and opt-outs. Verify the account for the target host. Never infer it from the repository owner, commit identity or a bot.

With [GitHub CLI](https://cli.github.com/manual/gh_pr_create), use `gh pr create --draft --assignee @me` for a Draft. Omit `--draft` only when opening as Ready. If the creation tool lacks an assignee option, [add the assignee](https://docs.github.com/en/rest/issues/assignees#add-assignees-to-an-issue) to the new PR in its base repository. Preserve existing assignees and skip duplicates.

If the account cannot be confirmed or lacks permission, publish without assigning and report the limitation. Verify the saved list. After an ambiguous error, locate the PR before retrying. Report any missing assignment with the PR URL. Never duplicate the PR, request reviews, or change linked issues to resolve an assignment failure.

## Reconcile the result

After publication or a revision push, compare the hosted base, head, diff, title, body, draft state, assignees and closing links with the intended submission. Inspect [CI checks](ci-checks.md) for this revision. For a metadata edit alone, verify the requested fields and any affected links. If a ref moved, reassess what changed before relying on earlier results. Report the URL, verified state and unresolved conditions.
