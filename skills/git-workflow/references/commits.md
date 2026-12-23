# Commit only the intended change

## Form a coherent unit

Read project instructions, commit conventions and relevant recent history if present. Compare the request to the actual changes. Keep a behavior change together with its regression tests and directly required documentation. Split independently useful changes such as an unrelated refactor. Aim for a buildable, understandable sequence that can be reviewed or reverted in parts. Avoid arbitrary splits by file type or size.

For a plan or message only, stop after drafting. For staging or a commit, check the operation state first. Follow [history and conflicts](history.md) for merges, unresolved paths or sequencer operations.

## Select the right content

From the repository root, inventory the index, working files and untracked paths. Use NUL-delimited paths in automation. Inspect only relevant paths and treat names literally, including spaces, wildcards and leading dashes. Check both names of a rename and avoid selecting directories recursively by accident.

For staging alone, add only the requested files or hunks, preserving earlier selections. Check what changed in the index and what remains in the working tree, then stop before the commit procedures below. If asked to unstage, preserve working files and all other index entries.

| Situation | Procedure |
| --- | --- |
| The user wants exactly the complete staged set | Review the cached diff, including staged additions on an unborn branch. Commit the index without path arguments. Leave later working edits alone. |
| The index is empty and the intended paths are complete | Stage just the selected changes. Inspect the cached patch and names before committing. |
| Other files are staged and the selected paths are whole, disjoint changes | For paths known to Git, preview and commit just those working versions with the path-limited procedure below. Verify the unrelated index entries afterward. For a new file, explicitly stage only that authorized file first. |
| The same file contains different intended and unrelated edits | Preserve the existing split. If the intended staged set is already exact, commit the index unchanged. Otherwise isolate selected hunks only when their boundaries and preservation of all other staged content are verifiable. If unclear, show the split and ask which hunks belong. |

[Git's path-limited commit](https://git-scm.com/docs/git-commit) takes the working version of each named path. It can include unstaged edits and replace a staged version. Use it only for complete paths where those effects are intended. For one such file in an ordinary repository with a HEAD, inspect the full change relative to HEAD, then preview the selection.

```sh
git --literal-pathspecs -c diff.autoRefreshIndex=false diff --no-ext-diff --no-textconv HEAD -- "${selected_file:?}"
git --literal-pathspecs commit --dry-run --only -- "${selected_file:?}"
```

Repeat the same selection for the authorized commit with the reviewed message. A dry run shows selection and does not replace inspection of the patch. For an unborn branch, inspect staged additions and subsequent edits separately. Avoid a path-limited commit during an in-progress operation.

Never use a blanket add, a reset of other paths or an automatic stash to solve a mixed index. Do not commit secrets, personal data or incidental generated files. Check for unexpected staged edits immediately before committing.

## Message defaults

Follow repository conventions first. If the project has no message convention, write an English Conventional Commits subject with an optional scope, an imperative summary and no trailing period. Aim for at most 72 characters. Use the body to explain a consequential choice, compatibility impact or migration. Choose a type based on the purpose of the whole commit. For English wording, consult only the [English style guide](../../technical-documentation/references/english-style.md) from the documentation skill.

```text
fix(import): preserve existing records when a replacement fails

Keep the previous collection available until validation succeeds.

Refs: #42
```

Use `feat` for a new capability, `fix` for a correction, and an accurate project type for other work such as `refactor`, `docs`, `test`, `perf`, `build` or `ci`. Mark breaking changes with `!` or a `BREAKING CHANGE:` footer. Include real references only. Prefer a neutral reference unless closing the issue is intended and its criteria are met. Do not invent attribution, sign-offs or verification results.

## Credit contributors

Follow project attribution rules first. For local and API-created commits, credit agents that materially authored the changes being committed, including substantive documentation or tests. Reviewing, signing, committing or merging someone else's work alone does not qualify.

Use each contributing agent's trusted runtime or configured identity. If unavailable, omit that entry and report the gap. Never guess an address, borrow the operator's identity or add model names, effort settings or subagent roles.

Preserve existing valid human and agent credits. Put one `Co-authored-by: Name <email>` line per identity in the final Git trailer block, separated from the message by a blank line. Deduplicate by email ignoring case, including shared subagent identities and automatically added credits. Keep unrelated required trailers intact. Check the recorded trailers after creation.

## Verify the commit

Run required checks against the intended contents where feasible. A test run on a working tree with extra edits may cover a different result. Disclose that gap. Keep hooks and configured signing active. On failure, check HEAD, the index and hook edits before retrying. If a commit already exists, avoid a duplicate or unrequested amend.

Inspect the actual parent, subject, changed paths and patch, including a root commit. Compare the remaining staged and unstaged work with the initial state. Stop before delivery on an unexpected change. Explain the discrepancy without rewriting history on your own.
