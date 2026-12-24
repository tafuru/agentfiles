# Write for the reviewer

Confirm the base and head commit IDs. Use the complete hosted PR diff for that revision or compare the merge base to the intended head. Exclude unrelated changes that landed only on the base branch. Read the relevant issue, final behavior, tests and current limitations. If only a proposal or a partial diff is available, label the draft's limits. Do not claim verified results.

For a targeted edit, check the full diff but change only the requested text. For example, when updating Verification, preserve the rest of the body, title and issue links. Flag material discrepancies elsewhere without rewriting those sections.

For a new or fully revised description, use the project's template or the [fallback PR template](../assets/pull-request.md). Keep required declarations. Remove unused prompts, empty sections and boilerplate. Small changes often need only a short summary, verification and an issue reference.

## Write the title and Summary for reuse

For new PRs, text drafts and authorized title edits, use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/). Follow the project's vocabulary and the [commit subject defaults](../../git-workflow/references/commits.md#message-defaults). Choose the type for the whole PR. Use `type: description` or `type(scope): description`, with `!` immediately before the colon for a breaking change. Describe the outcome in the imperative. Keep the title within 72 characters and omit the final period, Draft status, issue references and PR numbers. Add the PR number only when preparing the squash commit.

Write a self-contained Summary explaining what changes and why. Include material trade-offs or migration impact. It should read naturally as the body of a squash commit. Keep verification, issue links and review guidance separate. Use the equivalent overview in a required project template.

For example, a direct [squash](merge-policy.md#prepare-the-squash-message) of PR #123 titled `fix(import): preserve saved records when validation fails` produces this message.

```text
fix(import): preserve saved records when validation fails (#123)

Validate the replacement file before updating the collection so that an
invalid import leaves the previous records available.
```

## Help reviewers verify the result

- **Review focus.** When useful, identify a decision, invariant, risky path or reading order. Ask a precise question a reviewer can answer.
- **Verification.** Follow the [evidence guide](../../implementation/references/verification.md#report-verification) to connect scenarios to methods, current results and limits. Use a compact list or table. For blocked checks, state the impact and next feasible check. Include safe supporting evidence where needed. Omit private paths and sensitive data.
- **Remaining risk.** State limitations and their effect on review or merge. Include recovery steps for risky migrations. Check [issue completion](issue-completion.md) before choosing a reference or closing keyword.

For UI changes, include a sanitized comparison or recording when useful, and describe keyboard or assistive interactions affected. For performance, give comparable conditions and measured results. For stored data, verify recovery from interruption against nonempty data and after reopening where relevant.

## Edit the final state

When refreshing a description, cover the entire resulting change, including consequential side effects. Update stale passages and preserve others' contributions and required sections. Avoid timelines, commit-by-commit recaps and lists of review rounds. Keep unresolved evidence such as an unexplained intermittent failure visible.

For example, replace "Added validation, fixed the review comments and reran tests" with a concrete result such as "Replacement files are validated before the saved collection changes. Cancelling leaves the previous collection available after restart." Support the second sentence with evidence or explicitly identify it as unverified.

Before submission, check that a new reader can explain the change, its reason, the main risk, how it was checked and what remains unknown. Reconcile the text with the latest diff again before merging.
