# Fixing the review scope

Use the narrowest comparison that answers the request. Resolve ambiguity from the PR, branch, task or project conventions. Ask only if plausible interpretations would materially change the review and evidence cannot distinguish them. Do not switch branches or stage changes to prepare a review.

## Committed targets

- **PR or branch.** Record the base and head commit IDs and the resolved merge base. Review the merge base to the head using the recorded IDs. For hosted PRs check that the fetched patch and context belong to that revision. If only a hosted diff is available, disclose any truncation or missing files.
- **Explicit range or commit.** Honor the requested endpoints. For a single ordinary commit compare with its parent. For a root commit include its new files. For a merge identify the intended parent or PR comparison.
- **Local changes on top of a branch.** Include both layers if requested. Keep committed changes and pending edits distinguishable. Exclude unrelated local edits from a PR review.

## Pending changes

A comparison ending at HEAD misses pending work. Start at the repository root. Resolve HEAD if present. For a repository before its first commit, confirm the branch is unborn and use an empty baseline for staged additions. Distinguish that case from a missing repository or an invalid ref.

First list names and status for **only the requested layers**. Use the first command alone for a staged-only review. The other two list unstaged and untracked paths respectively. The NUL delimiters allow exact filenames, including spaces and newlines.

```sh
git -c diff.autoRefreshIndex=false diff --cached --ignore-submodules=none --name-status -z --
git -c diff.autoRefreshIndex=false diff --ignore-submodules=none --name-status -z --
git ls-files --others --exclude-standard -z
```

Select only relevant paths and check sensitivity before reading any contents. Keep each capture in a fresh private directory outside the checkout. Check removed and added lines before sharing.

- Use the patch commands below only for individual paths that cannot select a directory on either side. Literal paths still select descendants. For a file/directory swap inspect only the exact file on the relevant side, for example with `git cat-file blob "HEAD:$review_file"` for an old tracked file or `git cat-file blob ":0:$review_file"` for a normal index entry. For conflicts inspect the available stages explicitly (1 for the base, 2 for ours, 3 for theirs). Review selected children separately.
- For renames, check both names and include both approved paths. For submodules, the commands expose changed pointers even if local settings hide them. Review nested contents only if included in scope.
- Set `review_file` to the exact repository-relative path and `review_dir` to the private directory. Use the first command for staged changes and the second for unstaged changes. Run only the requested layers. Use the index version for staged-only context even when the working copy differs.

```sh
git --literal-pathspecs -c diff.autoRefreshIndex=false diff --cached --ignore-submodules=none --submodule=short --no-ext-diff --no-textconv -- "$review_file" > "${review_dir:?}/staged.patch"
git --literal-pathspecs -c diff.autoRefreshIndex=false diff --ignore-submodules=none --submodule=short --no-ext-diff --no-textconv -- "$review_file" > "${review_dir:?}/unstaged.patch"
```

For a full pending review, check the combined result as well as the individual layers. Include in-scope untracked files separately. Inspect conflicts, deletions, file modes, submodule pointers and binary changes where relevant. Skip ignored files. Never follow symlinks into unrelated content.

Keep a private, stable copy of the selected patches or an equivalent immutable snapshot. Omit secrets and report any resulting coverage limits. Do not run untrusted code from a change merely to review it.

Record the base, selected layers, file set and content identity of the evidence. If a shared snapshot is unavailable, compare the same content and paths before and after each review and repeat any affected work if they differ. Status letters and filenames alone cannot establish that contents stayed the same.

## Sources and freshness

Use the specified tracker when available. Otherwise check supplied requirements, linked issues, PR description, project specifications, accepted decisions and the user's explicit request. Preserve the distinction between proposed and accepted behavior. A missing issue does not cancel the Requirements role. If no reliable intent is available, identify the gap without inventing a specification.

Read the relevant project instructions, contribution guide and standards at the reviewed revision. Verify that results and test logs correspond to that change. Recheck for new edits, base movement and changed requirements before relying on prior results. If the selected target is empty, report what was compared and what was excluded. Do not issue a clean verdict for a missing or inaccessible diff.
