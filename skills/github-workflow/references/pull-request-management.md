# Publish and update a pull request

## Identify the delivery

Confirm the base and head repositories, branches, current commit IDs and intended issue scope. Before creating a PR, check for an existing PR for that exact comparison, including forks. Reuse it for the same work when authorized. Follow [PR writing](pull-request-writing.md) for the title and body and [issue completion](issue-completion.md) for closing links.

Editing the hosted title or description alone requires checking the current diff but no repository changes, new independent review, commit or push. Preserve fields outside the request. Before changing text on a queued or auto-merging PR, check the effect on the [squash message](merge-policy.md) and issue closure. Hold unsafe changes and report the conflict without changing delivery settings.

## Check the patch before delivery

Before opening a PR, including a Draft, or sending a revised patch, inspect the full diff against the current base. Run applicable checks and use `code-review` for every nonempty patch, including documentation-only changes. Reuse results when the target, requirements, relevant context, verification evidence and reviewer coverage still match.

Resolve blocking findings within scope and repeat affected checks and independent review after fixes. Report remaining blockers or missing required review and hold the affected submission. Use `git-workflow` for authorized pushes. When that workflow requests these checks, return the result without starting another push.

## Choose the state

- **Text draft.** Provide a title and body in the requested destination. No GitHub mutation.
- **Draft PR.** Default to Draft when asked to open a PR unless the user requests otherwise. Check for existing closing links before publishing where possible. If Draft is unavailable, explain the limitation and provide the text. Opening a ready PR requires authorization.
- **Ready for review.** Change state only in scope. The proposed behavior is settled, the complete diff and current body agree, and the reviewer has adequate evidence, a clear focus and explicit limitations. Disclose pending CI or other remaining merge conditions. Ready may notify reviewers. Avoid changing state merely because the prose is polished.
- **Ready to merge.** Check [merge policy](merge-policy.md) separately. No state or label by itself establishes merge readiness.

## Reconcile the result

After publication or a revision push, compare the hosted base, head, diff, title, body, draft state and closing links with the intended submission. Inspect [CI checks](ci-checks.md) for this revision. For a metadata edit alone, verify the requested fields and any affected links. If a ref moved, reassess what changed before relying on earlier results. Report the URL, verified state and unresolved conditions.
