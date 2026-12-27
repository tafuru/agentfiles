# Evaluate and perform a merge

Check stack membership before assessing or delivering a PR. For [stacked pull requests](stacked-pull-requests.md), apply the checks and message rules below to each included PR. Use the stack's asynchronous API for delivery. The GraphQL delivery examples below apply only to standalone PRs.

Assessments and message previews are read-only. Enqueueing can complete a merge, so require authorization for this PR. Use squash and prefer the target branch's merge queue. An enqueue-only request never authorizes a direct merge.

## Check the target and gates

Apply these checks to merge assessments and delivery. For a message preview alone, skip to [message preparation](#prepare-the-squash-message).

1. Re-read the PR on the intended repository. Verify open state, base, head, draft state, mergeability and the latest effective diff. Check that the description still matches all changes. If Draft, handle [readiness](pull-request-management.md) only within the request.
2. Match the reviewed revision to the current head, base context, requirements and test evidence. Inspect changes since review. Obtain fresh checks and independent review for affected work. Never carry approval forward solely because a PR number stayed the same.
3. Check [CI](ci-checks.md), formal approvals, repository protections, queue rules and the chosen merge method. Assess [review summaries](review-feedback.md#assess-the-latest-review), general comments and threads even when all required approvals are present. If an approval is missing, apply the [approval policy](#handle-missing-approval). Hold for blocking findings, missing checks required at this stage or essential unverified behavior. Separate pre-entry checks from checks that run only after enqueueing.
4. Require an [overall patch Pass](../../code-review/references/review-decisions.md#close-the-review) for this revision on every merge path. Verify independent Requirements and Engineering coverage, all applicable specialists and the Requirements [documentation verdict](../../technical-documentation/references/documentation-review.md), even if no documents changed. A justified no-update verdict satisfies only the documentation gate. If evidence is missing or stale, use `code-review` to fill the gap and reconcile the verdict before delivery. Hold for any unresolved blocker or material uncertainty, even with green CI and formal approval.
5. Verify the acceptance criteria for this PR's agreed scope. A deliverable can be complete while a broader issue remains open. Check [what would close](issue-completion.md) before acting. Hold the merge if it would close any unfinished issue or any issue outside the authorized closure scope. Correct the linkage only within scope, then recheck all closing targets before proceeding.

## Handle missing approval

Use the current GitHub review decision, applicable rules and reviews tied to the reviewed head. A resolved thread, a positive summary or an independent local review cannot supply a required GitHub approval.

If only formal approval is missing, report the reason, the evidence and any residual risk. An ordinary merge request, an administrator role or a repository bypass setting alone gives no permission to bypass. Hold the merge unless **all** of the following are true.

- The user explicitly authorizes an approval exception for this PR. List every PR the operation would include. Proceed only if the authorized PR is the sole target. A [stacked merge](https://docs.github.com/en/pull-requests/reference/stacked-pull-requests#merge-requirements) includes open PRs below the selected one, so only the bottom PR can qualify. Recheck scope if the revision or stack changes.
- Independent requirements and engineering reviews passed for this revision, including the documentation gate. All required checks for this stage passed, all threads are resolved, and no open question remains in review summaries or general comments. Hold for any blocking concern, outstanding change request or material verification gap.
- The approval count is the sole blocker. The project allows the exception, and the authenticated actor can bypass it through a PR while all other protections stay in force.

### Verify the scope of a bypass

GitHub's asynchronous merge API takes a boolean [`bypass_rules` option](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request-asynchronously). It can skip every rule the actor may bypass. It cannot select an approval count or a ruleset by ID. A PR-only permission limits how the actor can use an exception, not which requirements it skips.

1. Inspect [all applicable protections](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets#about-rule-layering), including inherited rulesets and branch protection. Verify the actor's [bypass permissions](https://docs.github.com/en/rest/repos/rules#get-a-repository-ruleset) for each. Treat hidden permissions as unknown.
2. Compare what GitHub enforces with and without the proposed operation. For example, a separate approval ruleset can raise the count from zero to one while a base ruleset the actor cannot bypass enforces the PR, squash and thread requirements. Only the count may change.
3. Hold if the only option disables branch protection, if any other requirement would lose enforcement (even a passing check), or if you cannot prove the scope. A green CI result does not establish that CI will stay required.

Recheck immediately before acting. If approval arrives, use the normal path. Otherwise retain the queue policy, squash method, message, head guard and issue checks. Hold if the delivery method cannot honor the exception without skipping a queue or another protection. Explain why the exception is justified and report its use and the verified outcome. Do not edit settings to make a merge possible.

## Prepare the squash message

Compare the current [PR title and Summary](pull-request-writing.md) with the full diff. Use `<PR title> (#<PR number>)` as the squash subject so readers can find the PR from `git log --oneline`. Take the number from the PR being merged, including each individual PR in a stack. Apply the 72-character limit to the PR title before adding the suffix. If the title already contains a PR or issue reference, propose a clean title and hold delivery until corrected. Respect required attribution and trailers.

For each PR, collect valid `Co-authored-by` trailers from the commits contributing to its reviewed diff. Exclude base history and other stack layers. Apply the [contributor rules](../../git-workflow/references/commits.md#credit-contributors) to previews and merges. Preserve the original identities even when a different agent merges. Never infer credits from the PR author, reviewers or merge operator. Keep trailers separate from Summary prose and verify the resulting commit.

- **Queued squash.** Verify that GitHub supplies the matching suffix exactly once. Hold if it is missing, duplicated, incorrect or unverifiable. The body may contain the Summary alone or the full PR description including the Summary. Check the entire generated message for unintended disclosures and closing links. If credits would be lost or their preservation cannot be verified, report the limitation and hold for guidance. Keep the queue preference.
- **Direct squash.** Set the numbered subject explicitly. After one blank line, use the Summary as the only prose and preserve its paragraphs. Append the deduplicated trailer block after a blank line when applicable. Exclude headings, template comments, verification, review notes, issue lists and commit history.

For an existing PR, use an unambiguous equivalent overview if the template differs. If the title or overview is missing, stale or incompatible, propose corrected text. Edit only within scope and recheck before proceeding. A merge request alone does not authorize rewriting the PR.

For a preview only, use the applicable format. If the PR has no number yet, show `(#N)` as a placeholder. Never submit a placeholder. If the delivery path is unknown, show the concise version and explain the possible queue format. Flag assumptions and stop. Do not run independent review, evaluate delivery gates, publish edits or schedule a merge.

## Choose one delivery path

Inspect effective queue rules for the exact base branch and the repository's squash settings. Hold on unknown rules, disabled squash, an incompatible method or an unsafe message. Keep bypass disabled except for the [explicit approval exception](#handle-missing-approval). Never change configuration, jump the queue or delete branches as a side effect.

- **Queue available.** Verify the [queue method](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) is squash. The server controls the message. [Enqueue inputs](https://docs.github.com/en/graphql/reference/pulls#enqueuepullrequestinput) cannot override it. Check the expected [squash defaults](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/configuring-commit-squashing-for-pull-requests). Confirm the result meets the queued format above and any stricter instructions for this PR. Hold if the format is unknown, the title or Summary would be lost, or the request cannot be satisfied.
- **No queue configured.** When direct merging is allowed, use a conditional squash with the exact reviewed head, numbered subject and prepared body including any trailers. For example, pass `mergeMethod: SQUASH`, `expectedHeadOid`, `commitHeadline` and `commitBody` as explicit [mergePullRequest inputs](https://docs.github.com/en/graphql/reference/pulls#mergepullrequestinput). Never switch to direct merge because a queue is slow, blocked or inaccessible.

Immediately before either action, recheck the base, reviewed head, PR text, closing effects and current queue or auto-merge state. A head guard covers only the head. Reassess changes before proceeding. If already queued or scheduled, verify its path and monitor within scope. Do not resubmit or silently replace it.

For the queue, use [enqueuePullRequest](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-a-pull-request-with-a-merge-queue) with `expectedHeadOid` set to the reviewed SHA. Wait for entry requirements. A generic `gh pr merge` can enable auto-merge if checks are pending. Do not schedule auto-merge without separate authorization.

## Verify the outcome

After a timeout or rejection, inspect remote state before retrying. Distinguish queued, auto-merge scheduled, removed, rejected and merged. For an enqueue-only request, verify entry and report the observed state. For a merge request, follow queue checks until completion or a concrete blocker. Never report entry as completion.

Verify the merged PR, destination and resulting squash commit, including its subject and body. Report discrepancies or inaccessible evidence without rewriting history. Reconcile linked issues and parents against their own criteria.
