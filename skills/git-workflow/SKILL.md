---
name: git-workflow
description: Manage Git branches, worktrees, staging, commit messages, commits, conflicts, history and pushes. Use for Git operations or advice about them. Coordinate GitHub delivery checks with github-workflow.
---

# Git workflow

Carry out the requested Git operation while preserving the user's work and the ability to explain exactly what changed.

## Match the scope

- Keep inspection, message drafts and split proposals read-only. For staging alone, verify the requested index changes and stop. A commit request ends with a verified local commit. Push only within the authorized delivery scope. A push request alone concerns existing commits.
- Follow the task and repository rules for naming, signing, issue references, checks and reviews. Use the defaults below when guidance is absent. Keep user-facing explanations separate from repository artifacts.
- Use Git for local history and remote refs. Handle hosting operations under their own instructions. A local merge, a pull request and a hosted merge have different effects.

## Check the starting point

Identify the repository root, current worktree, branch, starting commit and upstream where relevant. Account for detached HEAD and a branch with no commits. Check for operations in progress and distinguish staged, unstaged and untracked work. Inspect names before opening relevant content. Keep credentials, private data and unrelated changes out of commits, logs and reports.

Treat existing staged selections and concurrent edits as intentional. Recheck assumptions immediately before a write. If scope is uncertain, preserve the work, investigate and ask only for a choice that affects ownership, history or delivery. Do not manufacture a clean tree by unstaging, stashing, restoring or discarding other work.

When tracing a regression, compare the known good and bad revisions and inspect relevant patches read-only. Use [debugging](../investigation/references/debugging.md) to validate the first observed change. A history lookup does not authorize switching revisions in the user’s checkout. Use isolated copies for permitted experiments.

## Use the relevant procedure

- [Branches and worktrees](references/branches.md) for choosing a base, naming or creating a branch, switching context or isolating work.
- [Commits](references/commits.md) for staging, grouping changes, writing messages and verifying the result.
- [History and conflicts](references/history.md) for interrupted operations, merges, reverts, rebases, squashes and cherry-picks.
- [Push](references/push.md) for remote selection, review evidence, GitHub side effects, explicit destinations and rejected updates.

Do not bypass hooks or signing, alter Git settings, rewrite published work or delete refs as an incidental fix. Keep destructive actions within explicit authorization for the affected target. If a command fails, inspect the current state before retrying.

## Finish

Verify the result against the starting point and requested scope. Report the branch and relevant commit IDs, any remote ref actually updated, checks performed, and outstanding work or conflicts. Distinguish local completion from remote delivery.
