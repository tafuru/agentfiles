# Work with GitHub stacked pull requests

Use [GitHub's native stacks](https://docs.github.com/en/pull-requests/reference/stacked-pull-requests) for dependent changes that reviewers can evaluate in layers. Keep independent work separate. Verify host support and that every branch belongs to the same repository. If unavailable, report the limitation and propose a delivery order.

## Publish and review each layer

1. Check GitHub's [stack metadata](https://docs.github.com/en/pull-requests/reference/stacked-pull-requests-apis-and-webhooks) for existing PRs. The bottom PR targets the destination branch (trunk). Each higher PR builds on and targets the head branch immediately below it.
2. Review each layer's full diff against its immediate base. For a review alone, make no changes. For publication, follow [PR management](pull-request-management.md) per layer and describe each dependency and change. If checking trunk requirements needs a hosted PR or the trunk requests reviews on Ready, publish the dependent layer as a Draft first. Link it before the first Ready transition. Respect explicit publication instructions.
3. When authorized, create or extend the native stack with the [Stacks API](https://docs.github.com/en/rest/pulls/stacks) using PR numbers in bottom-up order. Append only new layers. Verify membership, order, trunk, bases, heads and hosted diffs. Matching branches alone cannot establish membership.
4. Check trunk rules before marking a layer ready. Verify the [automatic review request](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/code-review#triggering-an-automatic-pull-request-review) or result after Ready and after a base change. Linking a PR that was already ready or rebasing without a diff change may leave it without a review. If missing, report the gap. Request a review only when authorized and check for pending requests first.

## Update and sync

Fix the layer that owns the change. Identify affected descendants, queued PRs and automatic merges before writing. Follow `git-workflow` for each affected branch. When authorized, [update dependent branches](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/managing-stacked-pull-requests) from the bottom up to restore linear history. Even `gh stack sync` can rebase and push branches. Require authorization for every affected ref and operation. Preserve divergent work and avoid incidental pruning or history rewrites.

After an update, verify the chain and compare each affected layer with its reviewed diff. Repeat affected checks and independent reviews when the patch or its context changes, even if GitHub retains approvals.

## Merge from the bottom

1. List the [PRs GitHub will include](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/merging-stacked-pull-requests). Merging, enqueueing or enabling auto-merge covers the selected PR and every unmerged PR below it. If authority is unclear, ask whether the requested action covers those specific PRs. Hold if any are excluded. Auto-merge requires separate authorization.
2. Confirm linear history. Apply [merge checks](merge-policy.md#check-the-target-and-gates) and [squash message rules](merge-policy.md#prepare-the-squash-message) to every included PR under the trunk's protections and queue settings. Check issue closures across the group. GitHub limits bypass to the bottom PR. Keep `bypass_rules` off by default. Any exception must be allowed by the merge policy and explicitly authorized for the bottom PR alone.
3. Immediately recheck membership, trunk, bases, heads and delivery state. For API delivery use [`PUT /repos/{owner}/{repo}/pulls/{pull_number}/merge-async`](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request-asynchronously) with `sha` set to the selected PR's reviewed head. It cannot pin the other heads. When each head must be pinned individually, merge one bottom PR at a time only if staged delivery is authorized. Otherwise hold.
   - **Queue configured.** Set `merge_action=merge_queue`. Verify that the queue uses squash and generates an acceptable message for each PR. Omit direct merge options.
   - **No queue.** For an authorized direct merge use `merge_action=direct_merge` and `merge_method=squash`. Set `commit_title` to the numbered squash subject for that PR and `commit_message` to its Summary plus any trailers for that PR. The API offers one pair per request. Hold grouped delivery if individual messages cannot be verified.
4. [Poll by UUID](https://docs.github.com/en/rest/pulls/pulls#get-the-result-of-an-asynchronous-merge) while pending after `202`. On `409`, inspect the existing request and follow its UUID. Report failures and recheck state before retrying. Verify PR states even after `200`. For `enqueued`, verify entry and follow the queue separately for a merge request. Recheck higher entries after an ejection.
5. Verify one squash commit per merged PR on the trunk, its message and issue effects. After a partial merge, check GitHub's automatic rebase and retargeting of the next PR before continuing.
