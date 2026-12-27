# Push an identified revision

## Before sending

- Confirm that delivery to the intended remote and branch is in scope. Identify the actual push destination, including URL rewrites and multiple push URLs. Avoid disclosing credentials. Resolve ambiguity about forks, protected branches or distinct destinations before transmitting.
- Inspect [pre-push hooks](https://git-scm.com/docs/githooks) before contacting the remote. Even a dry run can invoke a hook that writes files or sends data. Use a dry run only if contact and possible hook effects are in scope. For advice or an offline preview, inspect local refs and label remote state unverified.
- Check the destination ref and record its current remote tip or confirmed absence. Identify the precise local commit and review the **entire** outgoing range, including earlier commits. For a new branch, compare against its verified base and account for any other history the remote would receive.
- Check project rules for tests, signing, independent review and branch protection. Verify that the approved scope matches the outgoing revision and current requirements. After fixes, rerun affected checks and the required independent review. Report missing evidence. Do not bypass a required gate.
- A dirty working tree does not join a push. Verify that the user expects the committed version. Never silently commit leftover edits.

## Check GitHub destinations

For a GitHub branch push, use `github-workflow` to identify the destination repository's default branch and all open PRs whose head or base matches the exact destination repository and branch. For forks, include relevant upstream repositories. Apply each relevant check before changing the ref.

- **PR head.** Apply the selected GitHub workflow's PR delivery checks to the full proposed diff against each current base, including documentation-only changes. Reuse valid review and test evidence. Check intended issue closures and whether an existing auto-merge or queue could deliver the revision automatically. If so, check the GitHub workflow's merge method, message and delivery requirements for the new revision. Hold an unsafe automatic delivery before sending. Report other discrepancies without changing PR settings or text.
- **PR base.** Check how the proposed base changes each comparison, review evidence and any queued or automatic delivery. For [stacked PRs](../../github-workflow/references/stacked-pull-requests.md#update-and-sync), include affected descendants. Hold an unsafe update. A push to the base grants no authority to update dependent branches.
- **Default branch.** Use the GitHub workflow's issue completion checks for the entire outgoing range. Include other PR heads newly reachable from the default branch. Hold an unintended or unverified merge even if the commit messages are neutral.

Keep GitHub checks read-only. A push alone authorizes no PR edits, readiness changes or issue updates. Report visibility limits, including inaccessible private forks. Hold the affected push if a material effect remains uncertain.

## Limit the update

Use a single explicit destination ref and the verified source commit ID. Check for mirror configuration, automatic tag following, recursive submodule pushes and unexpected push settings. Avoid broad updates or extra refs.

Prefer a normal fast-forward push. On rejection or an ambiguous network failure, [verify the effect](../../implementation/references/verification.md#pass-evidence-between-skills) on the intended remote ref. Withhold a repeat while the outcome is uncertain. Preserve new remote work. A request to push does not authorize rewriting remote history.

For a specifically authorized replacement of shared history, review what will be displaced. Use a [lease with an explicit expected remote commit](https://git-scm.com/docs/git-push) for the one target. If the lease fails, reassess the difference. Never advance the expected value merely to make the retry succeed.

## Confirm delivery

Check the result for the intended destination and compare the remote branch ID to the selected commit when accessible. If the state is uncertain, report it. Verify that no extra ref was sent. Do not infer CI success, issue closure, PR creation or a hosted merge from a successful push.

On GitHub, use `github-workflow` to verify each affected PR's hosted head, base, full diff, CI status and closing links. After a direct push to the default branch, also verify the resulting state of any indirectly merged PRs and affected issues. Report discrepancies and anything still unverified.
