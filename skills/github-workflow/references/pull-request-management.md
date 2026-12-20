# Publish and update a pull request

## Identify the delivery

Confirm the base and head repositories, branches, current commit IDs and intended issue scope. Before creating a PR, check for an existing PR for that exact comparison, including forks. Reuse it for the same work when authorized. Follow [PR writing](pull-request-writing.md) for the title and body and [issue completion](issue-completion.md) for closing links.

Editing the hosted title or description alone requires checking the current diff but no repository changes, new independent review, commit or push. Preserve fields outside the request. Before changing text on a queued or auto-merging PR, check the effect on the [squash message](merge-policy.md) and issue closure. Hold unsafe changes and report the conflict without changing delivery settings.

## Check the patch before delivery

Before opening a PR, including a Draft, or sending a revised patch, inspect the full diff against the current base. Run applicable checks and use `code-review` for every nonempty patch, including documentation-only changes. Reuse results when the target, requirements, relevant context, verification evidence and reviewer coverage still match.

Resolve blocking findings within scope and repeat affected checks and independent review after fixes. Report remaining blockers or missing required review and hold the affected submission. Use `git-workflow` for authorized pushes. When that workflow requests these checks, return the result without starting another push.

## Publish within scope

A text draft stays in the conversation unless another destination is requested. For a new GitHub PR, follow explicit instructions first. Default to Draft unless the user or their standing instructions request Ready when merge checks pass. Honor explicit requests to stay in Draft. If a required Draft is unavailable, report the limitation and provide the text.

### When to mark a PR ready

When the user wants a PR marked ready as soon as merge checks pass, apply the following rules.

- **Open as Ready** only when all applicable [merge checks](merge-policy.md#check-the-target-and-gates) are verifiable and pass before publication. Verify the proposed base, head, full diff, title, body and issue effects against the intended submission. Check repository rules, reviews and test evidence. Do not infer readiness from a green CI run alone.
- **Open as Draft** if publication checks pass but merge evidence is missing, uncertain, or depends on the hosted PR. For this new PR, follow pending checks during the task until they finish or a blocker is clear. Mark it Ready once the hosted revision, reviews, text, closing links and applicable merge checks have been reverified and pass. If a check fails or evidence is stale, keep the PR in Draft. Report the blocker. Never promote a pre-existing Draft on a status check, assessment or unrelated edit.
- **Avoid circular checks.** Exclude the Draft flag itself and checks that can only start after Ready or queue entry. Identify these explicitly and check them at the appropriate stage. [Marking Ready](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/changing-the-stage-of-a-pull-request) may notify code owners. Ready for review does not establish final merge eligibility or authorize auto-merge, enqueueing or merging.

### Self-assignment

When the user or their standing instructions request self-assignment, add the authenticated user's login as an assignee on each new PR, including Drafts. Respect explicit assignee choices and opt-outs. Verify the account for the target host. Never infer it from the repository owner, commit identity or a bot.

With [GitHub CLI](https://cli.github.com/manual/gh_pr_create), use `gh pr create --draft --assignee @me` for a Draft. Omit `--draft` only when opening as Ready. If the creation tool lacks an assignee option, [add the assignee](https://docs.github.com/en/rest/issues/assignees#add-assignees-to-an-issue) to the new PR in its base repository. Preserve existing assignees and skip duplicates.

If the account cannot be confirmed or lacks permission, publish without assigning and report the limitation. Verify the saved list. After an ambiguous error, locate the PR before retrying. Report any missing assignment with the PR URL. Never duplicate the PR, request reviews, or change linked issues to resolve an assignment failure.

## Reconcile the result

After publication or a revision push, compare the hosted base, head, diff, title, body, draft state, assignees and closing links with the intended submission. Inspect [CI checks](ci-checks.md) for this revision. For a metadata edit alone, verify the requested fields and any affected links. If a ref moved, reassess what changed before relying on earlier results. Report the URL, verified state and unresolved conditions.
