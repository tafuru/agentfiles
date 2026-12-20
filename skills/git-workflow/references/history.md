# History and conflicts

Read Git's current operation state, the initiating request, affected refs and unmerged entries before taking action. An operation can be active even after every conflict is staged. An unmerged index can exist without an active operation. Do not start another operation or split its index while it is in progress.

## Choose the operation

| Intent | Consider | Verify |
| --- | --- | --- |
| Integrate a branch locally | Fast-forward or merge under project policy | Source, target, ancestry and expected parents |
| Undo a shared change | Revert with a new commit | Affected behavior, subsequent dependencies and the intended mainline for a merge |
| Replay selected commits | Cherry-pick | Exact commits, order, prerequisites and equivalent changes already present |
| Reorganize a private series | Rebase, squash or amend within authorized scope | Original base and tip, exact range, new base and whether anyone depends on the old IDs |

Check for ignored files that an incoming tree could overwrite. Preserve them before changing the checkout. For a [merge](https://git-scm.com/docs/git-merge), use `--no-overwrite-ignore` where supported. Inspect automatic stashing and ref updates. For a single-branch [rebase](https://git-scm.com/docs/git-rebase), use `--no-update-refs` where supported and verify the other branches stayed put.

Record the initial commit IDs and a recovery path before rewriting. Confirm scope if shared history would change. Never infer permission to rewrite or force-push from a request to clean up a message. Afterward, compare the intended patches, final tree, ancestry and tests. If history moved unexpectedly, preserve both versions and reassess.

## Resolve a conflict

1. Identify the operation and its owner. If the request concerns unrelated work, leave the operation intact. Continue or abort only when the user's request covers that choice.
2. Compare the common base and available sides, surrounding code and intended behavior. During rebase the labels for the sides can be counterintuitive. Inspect the actual commits. Consider rename/delete conflicts, binary content and submodule pointers separately.
3. Resolve only the agreed paths. If two outcomes imply materially different behavior and the requirements do not decide, ask about that behavior. Avoid choosing an entire side automatically.
4. Review the resulting diff, check for unresolved entries and leftover markers, then run relevant checks. Use the operation's own continuation when authorized. If another conflict appears, reassess that step. On abort, ensure the prior state is recoverable and verify what remains.
