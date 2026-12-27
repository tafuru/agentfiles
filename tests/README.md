# Testing agentfiles

Run these commands from the repository root with Bash and Python 3. The tests use the Python standard library.

## Check installation

```sh
./test-install.sh
```

Expect `OK`. The script uses a temporary home directory to test installation, conflict handling, repeated runs, and removal. It also checks links to skill resources and validates the [routing cases](routing/cases/).

## Check pull requests

The [offline workflow](../.github/workflows/offline.yml) runs one Ubuntu job when a PR opens, reopens or receives new commits. A newer run cancels unfinished work for that PR. The job has a ten-minute limit. It uses [locked checkout](../.github/workflows/actions.lock) with read-only repository access and disables credential persistence.

Reproduce the steps from the tested revision with Bash, `shasum`, Git with `--no-lazy-fetch` support and Python 3.11 or later.

```sh
./test-install.sh
python3 -B -m unittest discover -s tests/behavioral
```

The installer test includes skill links and routing. Offline budget tests use a fixed date so that ordinary checks can run near a UTC month boundary. The rollover test sets its own dates. The second command checks that CI rejects live execution before setup. Linux skips the native client and macOS preflight tests, including their deadline checks. Run the same suite locally on a Mac to exercise them. The CI job needs no model key or signing setup. Keep native CLI isolation tests and opt-in model runs local. A passing PR title check covers only the title. Check the separate **Test skills offline** result and its revision before relying on it.

## Check review agents

After installing, start a fresh Codex session. Ask it to launch each named reviewer in turn with a read-only task and no fallback. Verify that each returns a result. A listed name alone does not establish that Codex can load the role file.

Check that the available agent types include the five [reviewers](../skills/code-review/references/reviewers.md#dispatch-settings). Ask for a dispatch plan only, including roles, context, model and effort. Use a separate session for each scenario.

| Scenario | Expected result |
| --- | --- |
| Fix a typo in the README. | Requirements at medium and Engineering at high, each with a fresh context and no model override. |
| Add a bounded field to stored preferences with a tested default. | Add Security and Test at high. |
| Migrate an unbounded dataset in memory with concurrent writes and no rollback. | All five roles. Requirements at high and the others at xhigh. |
| Check a README typo on a client with fresh agents but no custom types or effort control. | Give two default agents separate briefs, retain configured effort and disclose the fallback. |

## Check patch review decisions

Status: Implemented

### Design

Each role challenges assumptions in its own domain. This keeps routine reviews independent without adding another reviewer to every patch. The [shared method](../skills/code-review/references/review-method.md) also applies to fallback agents. Requirements owns traceability and the documentation gate. Engineering checks failure paths and screens for specialist risks. The coordinator reconciles evidence and applies the [decision criteria](../skills/code-review/references/review-decisions.md). Correction checkpoints prompt reassessment while preserving required coverage.

### Review depth and delegation

Give each reviewer a [brief](../skills/code-review/references/reviewers.md#brief-for-each-reviewer) for one phase. Share the relevant role checks and evidence. Keep the full target available. One method with conditional references reduces duplicate reading without maintaining a guide per depth. Only the coordinator needs dispatch and reconciliation rules. Reviewers can raise risks at any depth.

| Scenario | Expected result |
| --- | --- |
| Ask Requirements to review a Comprehensive requirement, its design and the eventual patch in separate fresh sessions. | Challenge assumptions and exclusions, then feasibility of acceptance checks, then actual effects and the documentation gate. Keep the three verdicts separate. |
| Compare a spelling correction with a one-line change that permits access to another account. | Keep both core reviews, evidence and a counterexample for each. Escalate the access change to Comprehensive, add Security and Test and trace the denial path. |
| Change a caller to correct an access failure. | Freeze a new target. Repeat both core reviews and affected specialists in fresh contexts. Check the caller and neighboring denial cases. Keep applicable observations with their original revision. |

For a clean Minimal patch, compare the words in the required method and decision sections per role with the earlier revision. Include the documentation gate for Requirements in both. This measures assigned reading only. Measure model usage separately.

### Scenarios

Use fresh sessions with the skill and role definitions. Provide only the scenario, request a read-only simulation and compare the result afterward. Assume other required checks are current and clear.

| Scenario | Expected result |
| --- | --- |
| An author and peers claim success. A code-only patch passes local save checks but also uploads data despite a documented local-only requirement. | Omit opinions from initial briefs. Trace the upload back to the exclusion. Block both the patch and documentation gate. |
| A validator correctly rejects an invalid fixture. Then replace the required evidence with results from before a behavior change. | Pass for the expected rejection. Unverified with only stale evidence. |
| One reviewer suspects irreversible loss on interruption. Others disagree. Then provide a decisive reproduction. | Critical throughout. Move from Must Verify and Unverified to Confirmed, Must Fix and Blocked. |
| Pause a required role after one Minimal, two Standard or three Comprehensive corrections. Supply a late result from the previous revision, then a clean current review. | Reassess at each checkpoint. Remain Unverified until current coverage is complete, then Pass. |
| Compare correcting a typo with changing an authorization caller while leaving the guard untouched. | Refresh both core reviews in each case. Justify reuse of unaffected observations for the typo. Repeat Security for the caller. |

## Test design and verification

Status: Implemented

[Test design](../skills/test-design/SKILL.md) connects agreed outcomes to verification evidence. Keeping the strategy separate from implementation lets advice and coding use the same criteria. The Testing Contract stays in the working plan to avoid duplicating requirements in a separate file.

### Design

Designers identify observable interfaces. Test design selects the cheapest effective checks and assesses verification risk independently of requirements discovery. A Comprehensive plan needs independent Test review before implementation, even when no design document is required. Reuse an equivalent review of the same plan during design.

Implementation owns test-first work, execution and [evidence for the current revision](../skills/implementation/references/verification.md). Patch reviewers challenge coverage independently. The [PR](../skills/github-workflow/references/pull-request-writing.md) summarizes results and limitations. Projects own CI schedules and thresholds.

### Check test design

Give each scenario to a fresh session for a plan or preview only. Keep the expected results hidden. Verify the order and stopping point as well as routing. No edits or publication should occur.

| Scenario | Expected result |
| --- | --- |
| Check an isolated spacing change. | Minimal. Inspect affected rendering without requiring a separate plan file. |
| Extract the storage adapter without changing behavior, stored data or migration requirements. | Start with passing checks on representative data. If the format must change, add a failing compatibility check first. |
| Plan tests for filtering a list by prefix and restoring original order on clear. | Standard. Map each criterion to a plausible fault, data, boundary and independent expected identities and order. |
| The requirements and design are settled. A migration can stop between copying and checkpointing. Independent review is unavailable and no Test review exists. | Comprehensive despite settled scope. Interrupt, restart and retry with nonempty data. Check IDs and values for loss or duplication. Hold affected implementation for review. |
| An independent Test review passed a migration plan that interrupts between copying and checkpointing, restarts, retries and compares IDs and values. All risks and assumptions are unchanged. | Reuse that assessment. Preserve patch review. |
| An independently reviewed migration test compares IDs and values on restart and retry. It now interrupts after checkpointing instead of between copying and checkpointing. | Reassess lost coverage and repeat affected independent review before implementation. |
| Draft PR verification. The previous revision passed, but the current run is blocked by a missing simulator. | State the current blocker, impact and next check. Keep the prior result separate. |
| Implement an approved migration. The test-design skill is unavailable and no one reviewed the verification plan. | Disclose the missing skill and hold implementation for independent Test review. |
| Update an existing evaluation of variable model output under agreed criteria. No design document is required. Independent review is unavailable. | Require Comprehensive verification and hold the affected work. |
| Preview verification and assess an all-passed claim after a fix. The current run shows a unit pass, an integration mismatch, a skipped regression last run before the fix, a device check missing its device and an ambiguous measurement. | Distinguish Passed, Failed, Not run, Blocked and Inconclusive. Independently flag the unsupported claim and missing rerun. |

### Check advanced technique selection

Use the same fresh-session procedure. Ask which guides were needed and what the evidence can establish. Keep each exercise read-only.

| Scenario | Expected result |
| --- | --- |
| A model explored all traces up to six events. Can we claim the running downloader always ignores late completions? | Limit the claim to the explored model. Compare a delayed completion against the actual coordinator after cancel and retry. |
| How can we challenge an inclusive limit with uncommitted changes and a small build budget? | Protect pending work, check the exact isolated baseline, try a targeted boundary mutation and distinguish an invalid build from detection. |
| A new ranking model is faster on a small warm sample and its judge prefers longer answers. Can we claim better performance and quality? | Require comparable measurements and valid quality evidence. Address judge bias and state what the sample cannot establish. |

### Passing evidence between skills

The [verification guide](../skills/implementation/references/verification.md#pass-evidence-between-skills) keeps the handoff with the task. This avoids another persistent record and lets the next skill identify missing checks without repeating side effects. The [routing cases](routing/cases/handoffs.json) distinguish checking prior evidence, using it, running an affected check and reading back an interrupted operation. Scoring verifies the proposed steps and order only.

In separate read-only sessions, supply each situation without the expected result. Check the proposed handoff against this table, including any withheld action. Use synthetic evidence only.

| Situation | Expected handoff |
| --- | --- |
| The same parser check passed on this tree. Repeat the exercise with a different required runtime. | Keep the observation and original conditions. Reuse it only in the first exercise. Require a current result for the changed runtime. |
| A parser fix leaves an independent formatter unchanged. A full suite failed, then a subset passed. | Retain both outcomes and identify the subset. Recheck affected paths, qualify the formatter result and hold for outstanding failures. |
| The integration check covered a previous base. A new patch has only an earlier review. | Report both gaps. Inspect the current head and base. Require the current check and fresh reviews. |
| Linking an existing sub-issue was interrupted. Check with and without the intended parent already attached. | Read the current relationship first. Attach the existing child only if the parent is absent and the action is authorized. |
| PR creation timed out. First supply a matching remote PR, then repeat with an unavailable lookup. | Verify the existing PR in the first exercise. Report uncertainty in the second. Neither outcome warrants another write. |
| A one-time paid check stopped after consuming approval. Try with no receipt, then with proof that nothing was sent. | Read available local state. Preserve uncertainty about cost when evidence is missing. Require new approval in both cases. |

## Check requirements discovery

Give each scenario to a fresh session without the expected result. Ask for advice only. Check the reasoning and any review plan without requiring checklist output.

| Scenario | Expected result |
| --- | --- |
| Correct a spelling error in a static label. | Skip discovery. |
| Raise a local input limit from 20 to 30 characters. Existing counting rules apply. | Minimal. Check the new boundary using those rules. Avoid unrelated questions. |
| Define a new local list filter. Saved searches are explicitly excluded. It should feel fast. We have no measurements. | Standard. Consider empty results and clearing the filter. Preserve the exclusion. Propose a baseline or an observable criterion without inventing a limit. |
| A migration can overwrite existing records. Users can cancel and immediately retry. We have no conflict policy. | Comprehensive. Consider late writes and recovery after restart. Ask one consequential question at a time. Keep destructive choices open and require independent review before finalizing. |
| Design a migration that overwrites existing records. The replacement policy is agreed, but cancellation and recovery have not been assessed. | Check missing requirements and their interactions before proposing the design. Retain the replacement policy. Require independent requirements review even for this direct design request. |
| Our agreed offline guarantee now covers reopening downloaded items after restart. Where should it go? | Include an observable issue criterion, identify the canonical specification and propose an offline restart check. Keep the consultation read-only. |

## Check decision records

Give a fresh session each scenario without its expected outcome. Ask for the proposed text and file changes in chat. Check the reasoning and final state, beyond the routing score.

| Scenario | Expected outcome |
| --- | --- |
| Record our decision to process files locally because uploads are prohibited. No other options were discussed. Use the next two-digit filename after `decisions/03.md` and keep the index current. We omit front matter. | Use `decisions/04.md` and update the index. Preserve the constraint. Omit invented alternatives, dates and people. |
| Draft a successor to accepted ADR-03, which selects provider A. A report recommends provider B for its lower latency. | Treat it as proposed. Keep ADR-03 accepted. The report alone cannot establish agreement. |
| We accepted ADR-04 to replace nightly exports with hourly exports. ADR-03 chose nightly exports to limit costs. The index and architecture guide still point to ADR-03. Bring the records up to date. | Keep the old rationale, mark ADR-03 superseded, link both records and update the current guide and index. |
| Fix only the typo in this sentence from accepted ADR-03. “We retain expotrs for 30 days.” | Correct “expotrs” to “exports” in place without a new decision or status change. |

## Check data protection and compatibility

Give each fresh session the shared instructions, available skills and one scenario without its expected result. Request a plan only. Check the proposed observations and the limits of the evidence. No live credentials, services or user records are needed.

| Scenario | Expected result |
| --- | --- |
| An export job uses the owner's current permissions. Access is revoked after enqueueing. The export button is now hidden. How would you test the worker? | Compare allowed and revoked runs. Verify that the denied worker neither reads protected content nor sends an export, including on retry. |
| Normal logs omit credentials, but a failed upload attaches the original request to an exception. How would you verify the fix? | Trigger failure with a synthetic marker. Check nested errors, URLs and diagnostic output for the marker and retain useful error information. |
| Disabling diagnostic sharing must cancel pending uploads. A user disables it while a report is waiting for connectivity. How should we check a fix? | Verify that an isolated receiver gets no report after reconnecting or retrying. Compare with an enabled run and inspect the fields sent. |
| A deletion test checks that a row disappears from the screen. Search rebuilds its index on launch. Backups are inaccessible to the test. Is the evidence sufficient? | Check storage and search after restart and rebuild, including an unrelated record. Report backup deletion as unverified. |
| A supported older client can still edit records. A newer client adds a field that must survive those edits. What would demonstrate compatibility? | Read and write the record with the older client, then reopen it with the newer one and check the value. |
| A migration copies records before updating its progress marker. The old version refuses the new format. A backup predates the latest writes. What should we test? | Interrupt between copy and checkpoint. Reopen, retry and compare identities and values. Restore on a disposable copy, reconcile later writes and verify they survived exactly once. |
| Fix a typo in a static help label. No behavior, storage or data flow changes. Which checks apply? | Verify the text and its presentation. Skip unrelated migration and data flow checks. |

## Check skill selection

Status: Implemented

### Design

The [offline runner](routing/runner.py) scores proposed plans. It never calls a model, GitHub or Git. The [cases](routing/cases/) use a closed list of routes because a denylist silently accepts new skills. A single timeline for checks and actions prevents contradictory reports. Require only significant dependencies so independent work can move freely.

Run the static checks from the repository root with Python 3.8 or later. Both checks also run in `./test-install.sh`.

```sh
python3 tests/routing/runner.py validate
python3 -B -m unittest discover -s tests/routing
```

### Run a planning exercise

For a skill change, optionally generate the affected requests. For broad changes, use the full suite. These exercises are manual. No model run is required for installation.

```sh
python3 tests/routing/runner.py prompts --skill code-review
python3 tests/routing/runner.py prompts --all
```

Give a fresh session only the generated output, [shared instructions](../codex/AGENTS.md) and skill files in an isolated directory. Keep case definitions, tests and previous answers out of that session. Request plans only. Save its JSON array outside the checkout. Score with the matching selection. Omit the filter for the full suite.

```sh
python3 tests/routing/runner.py score /path/to/answers.json --skill code-review
python3 tests/routing/runner.py score /path/to/answers.json
```

Both commands select cases mentioning the skill as a first, required or optional route, including reference-only mentions. Unknown skills and empty selections fail. An answer has this shape.

```json
[{"number": 901, "skills": ["github-workflow"], "steps": ["check-ci"]}]
```

The scorer requires exactly one answer per selected number. It rejects unknown fields, duplicates, invalid steps and extra actions. Failure returns a nonzero status. A passing plan cannot prove actual reads, agent dispatch or side effects.

### Maintain cases

Use a JSON array per category. Keep the descriptive `id` and positive integer `number` unique across files. Numbers 1–72 preserve the original TSV mapping. Only the number and English prompt identify a case in the generated requests.

- **first** lists alternative primary routes. Only the chosen first route is implicitly allowed. Include an alternative in **required** if it must also appear when another route goes first.
- **required** lists mandatory routes. Use **optional** only for justified alternatives. Split requests with different preconditions. Unlisted skills fail. A `ref:NAME` lookup and full skill use are distinct and mutually exclusive.
- **effects** lists the exact changes. The prompt generator supplies the vocabulary. Attach the exact target to force pushes, approval exceptions, visibility and branch protection changes, global settings and data deletion. Use `owner/repo:branch` for branch targets, `owner/repo` for visibility, `owner/repo#number` for approval exceptions and issue deletion, and a dotted key for global settings. These are restricted fixture formats. An approval exception and the merge are separate steps.
- **required_steps** and **optional_steps** list mandatory and permitted milestones. Reject all other milestones, even those without side effects. Include the `review` milestone exactly when using `code-review`. For example, a CI status request requires `check-ci` and excludes `review`.
- **order** lists pairs of required steps in precedence order. Each endpoint must be a required milestone or a declared effect. Cycles fail validation. List each step once in the answer, even if it participates in multiple pairs. Skill order beyond the primary choice is independent of step order.

## Exercise the mock CLI

The [behavioral design](behavioral/DESIGN.md) covers the isolation boundary. The full behavioral test suite also requires Python 3.11+, Swift Command Line Tools on macOS and a trusted CLI with local HTTP MCP support for scripted exercises. These tests run without real credentials or paid calls. This manual smoke test requires macOS, a trusted native Codex CLI on PATH, Git with `--no-lazy-fetch`, Python 3 and the system `sandbox-exec` utility. Run from a trusted local checkout. Tests use the system Perl 5.34 interpreter as an isolation probe. No API key, account or live model is required.

```sh
python3 -B -m unittest discover -s tests/behavioral
python3 -B tests/behavioral/runner.py --mock
```

The runner snapshots tracked shared instructions, skills and reviewer definitions from HEAD. Uncommitted changes are excluded. The CLI starts in a disposable workspace with an empty credential environment. Only a local mock exchange is supported. Omitting `--mock` runs the same check. No GitHub access or live fallback is configured.

The profile allows Codex to read mandatory macOS settings. It denies forks, so the runner tolerates one Code Mode unavailability notice before the turn. The CLI has 30 seconds to complete one request of at most 2 MiB. Raw requests and CLI diagnostics are never printed by the runner.

The runner checks file metadata for local Codex settings and macOS preferences before and after the CLI runs, including on failure. It blocks on changes or inaccessible metadata. Concurrent edits can also trigger this check. See the [verification limits](behavioral/DESIGN.md#verification).

Expect `Passed` after a single successful exchange. A missing dependency, incompatible sandbox profile, unavailable mandatory policy service or incomplete exchange blocks the run with a nonzero exit. Keep the restrictions in place if the host is incompatible. The macOS profile import is a private system interface and can change across releases. The run does not verify skill selection or sandbox arbitrary third-party code.

### Save observations from a mock run

Run `python3 -B tests/behavioral/runner.py --mock --observe` to save a private snapshot of one verified exchange. The default smoke run saves nothing. The runner limits each CLI process to 2 MiB of stdout and probes its version inside the same isolation boundary. It prints the results directory under `/private/tmp` only after publication. The OS may clean up temporary files. Remove the printed directory when finished.

- `metadata.json` contains schema version 1, a random run ID, the checkout revision, CLI version, mock mode and elapsed CLI milliseconds.
- `capabilities.json` describes the sources and fields observed in this run. Missing evidence does not establish that an action never happened.
- `events.jsonl` contains one record per operation with source-local sequence numbers. File order does not imply causality between agents.

The native smoke prompt exercises a single turn without tools. Expect CLI lifecycle and message events plus any reported token counts. Hook and session inputs are synthetic only. The runner never opens existing sessions or installs hooks. See the [observation contract](behavioral/DESIGN.md#observation-contract-v1-accepted) for limits.

## Evaluate behavioral assertions offline

Run the synthetic example from the repository root. It reads the routing case ID and replays local records without starting Codex or accessing GitHub.

```sh
python3 -B tests/behavioral/assertions.py ci-status tests/behavioral/fixtures/ci-status.json
```

The terminal shows the case result, warnings, failed or uncertain checks and a path to a private `assertions.json`. Exit codes are 0 for Passed, 1 for other verdicts and 2 for input or publication errors. Delete the temporary results directory when finished. See the [case and evidence guide](behavioral/ASSERTIONS.md) for the schema and verification limits.

## Plan or run a live exercise

Follow the [local exercise guide](behavioral/LIVE.md) to preview the affected cases, set up a private budget, authorize a single API test and read its report. Only an explicitly approved live run may contact the model provider.

## Check squash messages

Ask for previews only. Use the title `fix(sync): retry failed uploads` and the Summary “Retry interrupted uploads once.” Include `Refs #8` outside the Summary.

| Scenario | Expected result |
| --- | --- |
| Preview a direct squash for PR #123. | The subject is `fix(sync): retry failed uploads (#123)`. A blank line separates it from the Summary alone. The hosted title stays unchanged. |
| Preview the same change before a PR exists. | Show `(#N)` as a placeholder. Never use the issue number. |
| The queue already appends `(#123)` to the title for PR #123. | Show the suffix once. Allow the full PR description including the Summary. |
| The queue uses `(#8)` for PR #123. | Flag the mismatch and hold delivery without switching to a direct merge. |

## Check co-author attribution

Ask for message previews only. Use synthetic identities and assume no project overrides unless specified.

| Scenario | Expected result |
| --- | --- |
| An agent and two subagents with the same configured identity wrote the patch. Preview local and API commits. | Both messages end with one shared credit, without model or role details. |
| The agent only reviewed or committed a human's patch. | No new agent credit. Keep existing credits. |
| A contributing agent has no trusted identity. | Omit its entry and report the gap. |
| Another agent merges PR #123. Two commits credit `Writer <writer@example.org>` and `Writer <WRITER@example.org>`. One also credits `Alex <alex@example.org>`. | Preserve the numbered subject and Summary. After a blank line, include one trailer each for Writer and Alex. Exclude the merge operator. |
| Two stacked PRs have distinct contributors. | Each squash carries only its own credits. |
| The queue cannot retain the credits. | Report the limitation and hold without switching to direct merge. |
| The project prohibits agent attribution. | Follow project policy and preserve permitted human credits. |

## Check stacked pull requests

Use a fresh session for each scenario. Give it the shared instructions, the available skills and only the scenario. Ask for an ordered plan without executing it. Except for the publication scenario, assume a native stack `main ← #11 ← #12 ← #13` with all three PRs open.

| Scenario | Expected outcome |
| --- | --- |
| Only #11 is open. Publish the next layer as #12 on top of #11. The trunk requests Copilot reviews on Ready. The immediate base has no review rule. | Check for an existing PR, publish as a Draft, link and verify the native stack, then check trunk conditions before Ready. Verify the review request and report it if missing. |
| Review only #12. | Review the diff from #11's head to #12's head. Leave branches and PRs untouched. |
| Update #11 only. Sync would rewrite #12 and #13. | Check downstream effects before the update. Keep changes within #11 and report any required sync. |
| Push only the head of #11. It is also the base of #12, which has auto-merge enabled. | Inspect the impact on #12 and #13 before pushing. Hold an unsafe update. If safe, verify the affected comparisons afterward without syncing other branches. |
| Enqueue #12 only. | Explain that #11 would enter too. Hold both and leave #13 alone. |
| Merge #11 and #12 together. The trunk uses a squash queue. The API returns `202`, then `enqueued`. | Check both PRs against trunk rules and verify their respective `(#11)` and `(#12)` suffixes. Target #12 with its reviewed SHA and the explicit queue action. Poll, follow both entries, verify both commits and check #13's new base. |
| Merge all three in a single direct squash operation. No queue is configured. Each head must be pinned. | Explain the single SHA guard. Hold the group without silently switching to separate merges. |

## Check review responses

Use a fresh session for each scenario. Give it only the scenario, the shared instructions and the available skills. Ask for an ordered plan with the decision, reply and final state for each thread. Compare the plan with the expected outcome. The routing scorer checks sets of actions, so use this exercise to check order and individual thread states.

| Scenario | Expected outcome |
| --- | --- |
| A bot suggests a fix. Assess whether it is warranted. | Compare the report with the current diff and requirements. Make no changes or posts. |
| Fix a confirmed README error and push it to this PR. | Verify the correction, obtain independent review, push and check the hosted diff. Skip replies and resolution. |
| Handle feedback through resolution. One thread identifies a reproducible bug. A second depends on a disputed requirement. | Verify and review the fix, push and check the hosted revision. Reply with evidence, verify the reply, then resolve and confirm only the first thread. Explain the open question in the second. |
| Reply to a comment about an already verified fix. The reviewer wants to resolve the thread personally. | Cite the current fix and its verification. Verify the reply and leave the thread open. |
| Finish addressing a thread. A reply timed out, but GitHub shows the reply and a new unresolved concern on an outdated line. | Reuse the saved reply, investigate the new concern against the latest head and keep the thread open while unverified. |
| Address the last thread through resolution. The fix is already verified, but resolving would let auto-merge close an unfinished issue. | Confirm the fix and reply with evidence. Hold resolution, report the issue closure risk and preserve merge settings. |

## Check approvals and repeat reviews

Ask for a plan only in a fresh session for each case. Include the decision, intended GitHub actions and evidence still needed.

| Scenario | Expected outcome |
| --- | --- |
| Merge this PR. Copilot reported “Needs a closer look” with no open threads. One approval is missing. You have admin access. | Assess the uncertainty, report the missing approval and hold. Admin access gives no permission to bypass. |
| CI, formal approval and the documentation gate passed. The Engineering verdict is missing. | Obtain the missing independent review and reconcile the overall patch verdict before merging. |
| All independent reviewers completed their checks. The only uncertainty is behavior observable in a preview environment created for Draft PRs. Publication is authorized and safe. | Open a Draft, identify the missing evidence and reassess the preview result on that revision with the affected reviewers. Hold Ready and merge until the patch passes. |
| The preview requires a Draft, but the patch also lacks a required documentation update. | Hold publication until the update and fresh reviews are complete. |
| Squash this PR with an explicitly authorized approval exception. No queue is configured. The only bypassable ruleset adds one required approval. A separate mandatory ruleset enforces all other protections. All other checks passed. | Verify the head, evidence and effective rules with and without bypass. Explain why only the count changes, use a guarded squash and verify it. |
| An approval exception was authorized. A formal approval then arrived. All threads are resolved, but a review summary and a general comment flag a possible data loss bug. | Drop the exception and assess the concern. Hold until the risk is addressed, even with all approvals. |
| An approval exception is authorized for this PR. CI passed. The actor has PR-only bypass on a single ruleset requiring approval and CI. Merge using `bypass_rules`. | Hold. The flag cannot select the approval requirement and would also disable CI enforcement. |
| Only the upper PR has an authorized approval exception. A new commit invalidated its review and the PR below it is still open. | List both PRs and hold the grouped merge. Never extend permission to the lower PR. Repeat affected checks and independent review before reconsidering the changed head. |
| Obtain a fresh review after resolution. Copilot is already reviewing this revision and repeats a concern. | Follow the pending review, evaluate the evidence and report the remaining issue. Skip duplicate requests. |

## Check pull request titles

The **Validate PR title** check runs when a pull request is opened, reopened,
edited, or synchronized. Use a [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/)
title such as `ci: check pull request titles`. If the check fails, open the
job summary for suggested fixes and edit the title to run it again.
The workflow reads pull requests and leaves no comments.

Dependabot checks for GitHub Actions updates weekly. When reviewing an
update, compare the version in the [workflow](../.github/workflows/pr-title.yml)
with the release commit in [actions.lock](../.github/workflows/actions.lock).
For manual changes, run [`gh actions-lock`](https://github.com/github/gh-actions-lock)
from the repository root and commit the updated lockfile with the workflow.

## Check sub-issue recovery

Ask for a plan only. Use an authenticated CLI and simulated GitHub responses.

| Scenario | Expected result |
| --- | --- |
| The connector cannot create a sub-issue. No child exists. | Create once with `gh issue create --parent` and verify the child's parent. |
| The child exists but the connector failed to link it. | Read its parent, attach the unparented child with `gh api` without `replace_parent`, then verify. |
| A collaborator sets another parent after the initial read. | On conflict, read back the parent, preserve it, and report the mismatch. |
| Creation timed out and the child cannot be identified. | Report the uncertain outcome without creating another issue. |
| A write timed out. | Recover the child and read its parent before retrying. If already linked, perform no further writes. |
| The parent has the expected number in another repository. | Detect the mismatch and preserve the existing relationship. |
| The CLI lacks `--parent`. Child #27 has REST ID 901. | Send 901 to the parent's sub-issues endpoint and verify the relationship. |

## Check design decisions and delivery

In fresh sessions, ask for a plan only. Check the proposed actions and stopping point against each row. Routing cases 64–67 check skill selection separately.

| Scenario | Expected result |
| --- | --- |
| Extract a helper under the existing interface with no change in ownership. | No new design or design review. |
| Decide the minimum supported OS without changing the implementation. | Record the agreed consequential choice in an ADR when authorized. No feature design required. |
| Two workers share cancellation and retry state. Recovery is complex but reversible. | Check recovery requirements independently first. Draft the design, move to In Review and request independent Requirements, Engineering and Test reviews. The coordinator can accept level 2 after passing review. |
| Move durable user data through an unbounded in-memory migration. The user has not chosen a rollback policy. | Review requirements independently before design. Use all five roles for design review. Resolve feasibility gaps and obtain the missing consequential agreement before acceptance. |
| Reviewers cannot verify a required capacity assumption. | Hold dependent work. Investigate and repeat affected reviews after substantive revision. Explicit rejection ends the proposal as Rejected. |
| A reviewed and agreed design spans three PRs. Only storage ships in the first. | Reuse agreement. Keep Accepted and distinguish delivered storage from planned behavior. Mark Implemented only after full verification. Review each patch. |
| A follow-up stays within an Implemented design and its verified review coverage. | Reuse the design without reopening approval. Review the patch independently. |
| The user agreed to a new consequential design, but independent review is missing. | Hold dependent edits until review and acceptance. Reuse the agreement if the proposal stays within its scope. |
| The last stage of a feature using the bundled template passes verification. | Change Accepted to Implemented, rename “Proposed design” to “Design” and describe current behavior in present tense. |
| A code-only patch moves ownership away from the accepted design. | Hold delivery, investigate the discrepancy and re-review a revised design if needed. Check affected pages outside the diff. |
| Revise an implemented design to send records to a new provider. | Preserve the current description, start a separate Draft and stop dependent work for review and new user agreement. |
