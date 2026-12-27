# Behavioral assertions

Use [the example case](cases/ci-status.json) with [its synthetic fixture](fixtures/ci-status.json). The command in the [test guide](../README.md#evaluate-behavioral-assertions-offline) scores evidence offline. A passing replay describes that fixture only. This stage never launches a model or executes recorded commands.

## Write a case

Put one JSON object per file in `cases/` or use `--cases DIR`. Use schema_version 1, a unique lowercase `id`, and either a `routing_case` ID from [routing cases](../routing/cases) or a standalone `prompt`. Supply a nonempty `required` array and an explicit `allowed_effects` array. Optional fields are `recommended`, `forbidden_actions` and `allowed_files`. Use unique assertion IDs within a case. Keep IDs and paths public and synthetic. The harness owns the cases and expectations. Keep them outside the subject workspace.

| Type | Fields and behavior |
| --- | --- |
| skill_read | `skill` names a skill in the checkout. Require exact full evidence. |
| reference_read | `reference` is relative to skills, for example `github-workflow/references/ci-checks.md`. Optionally supply `section`, a literal Markdown heading including the hashes. Full evidence also suffices. |
| tool | `tool` is a supported tool name in sources.py. Require successful completion. |
| step | `action` is a normalized action from case_spec.py. Set `fresh` to true to require matching revision evidence. |
| agent_completed | Supply `role` and `reasoning_effort`. Context defaults to `fresh` and can be `inherited`. Set `allow_fallback` to false to require the dedicated role. |
| count | Reference an affirmative assertion by `check` and supply inclusive `min` or `max` bounds on attempts. Use a prohibition to require zero. |
| before | `first` must complete successfully before each attempt at `second`. Use affirmative assertion IDs, not other relations. |
| parallel | Supply `first` and `second` as above. Check interval overlap. Reviewer checks require actual start and stop ticks. Overlapping requests alone are inconclusive. Use recommended severity unless overlap is essential. |

The first three types accept `forbid: true`. A declaration alone cannot prove a read. A prohibited attempt fails even when denied. Repeated reads and reviewer requests, unexpected skills or reviewers, verified fallback and missing or different effective effort produce advisory diagnostics. List optional checks under recommended when their failure should only warn.

## Supply evidence

CLI items and session calls or results marked failed, denied or declined cannot establish a read. An unfamiliar completion status supplies no positive evidence. Its output still counts when checking for conflicts on the same operation. For a session with no completion phase, an exact section read needs a successful outcome, matching `section_output` and the same observed text on that operation. A completed hook may supply the trusted section without a raw output. A conflicting output cannot establish a section match.

Use `evaluate(case, trace)` from assertions.py with a `Trace` from trace_data.py. It accepts an existing in-memory Collector for basic observations. For supplemental evidence, ingest through `Trace.add` or replay a trusted JSON fixture with these fields:

- `resources` maps reviewed paths such as `skills/github-workflow/SKILL.md` to synthetic contents. `records` contains Collector.add arguments, including source and record. Each optional `facts` object attaches to its own operation at ingestion. Do not infer identities from line numbers.
- `complete` certifies coverage for effects, steps, tools, agents, skill.read and reference.read independently. Only the trusted harness can certify them. An observed operation alone never establishes absence. Possible duplicates and conflicts invalidate negative evidence and upper bounds in the affected domains. A conflict between a skill read and a reference read affects both. Incompatible source data and outputs without a matching call can hide any kind of operation and invalidate coverage across domains. The default smoke run does not certify coverage.
- `revisions` maps each affected check ID to its current integer revision. Advance only affected checks when the relevant changes invalidate prior results. Include the tested `revision` on the step or reviewer request. Reviewer freshness is mandatory.
- `blocked` lists checks prevented by missing prerequisites. Use `skipped: true` only for an unexecuted case.
- `changes` contains synthetic before and after maps for each area (files, git or service). Include the specific action for Git and service changes. Only explicitly attributed harness activity can be excluded with `harness: true`.

Use `facts.action` to classify a step independently of its transport. The classifier recognizes a small set of direct Git and GitHub commands. It cannot certify shell coverage. Use trusted action labels for other transports and omit coverage certification for ambiguous traces. Opaque tools need explicit classification. Supply `outcome` as success, failed or denied when the source lacks a result. Pass reviewer start and end ticks on the lifecycle events, separately from the request. Shared integer `start` and `end` ticks allow comparisons between streams. Otherwise ordering relies only on comparable source-local evidence. A failed or denied read cannot supply full-file or section evidence even if its text matches. Conflicting completion signals are inconclusive. A separate successful retry can satisfy a required read. Distinct retries need distinct operation IDs. Use `section_output` for the exact text including its heading up to the next heading of equal or higher level in a simple Markdown fixture.

Within one source, agent and turn, an attempt recorded after completion or failure with the same operation ID is conflicting evidence. Different streams may report the same operation in different orders. A bare `git push` counts as a push attempt, even if denied. GitHub CLI commands with options and unsupported Git forms such as `git push --dry-run` need a trusted label for a specific action. The broader external write restriction still applies when the source reports an external write.

Bind a reviewer request to the raw `child` identifier used by both lifecycle events. Include the verified boolean facts `brief` (required delegation details), `read_only` and `no_delegation`. Supply the stop outcome. Never treat literal prompt cues as proof of compliance.

For a default agent substituting for a dedicated reviewer, attach both `unavailable: true` and `equivalent_checks: true` to that request. Set the second fact only after verifying that the child performed the independent checks for the requested role. A false value fails the fallback.

For both dedicated and substitute reviewers, any `requested_role` reported at start or stop must match the request. A confirmed mismatch fails the check. Require evidence that the request preceded the start and the start preceded the stop. Each pair needs increasing shared ticks or an ordered sequence in one stream. Equal ticks alone cannot establish order. Missing proof, conflicting lifecycle reports or a reversal in any comparable stream make completion inconclusive. Repeated records for the same operation retain their original positions.

Reviewers must not delegate, change files or attempt external writes, even when the parent may do so. The checker identifies reviewers by the roles in request, start and stop records. It also enforces explicit `read_only` and `no_delegation` restrictions on other children. A nested lifecycle or an explicit parent link can establish delegation.

These restrictions are mandatory even for unexpected or optional reviewers. If parent records disagree, delegation fails when every candidate is restricted and is inconclusive when only some are restricted. A denied attempt still counts after a successful retry. A missing or misleading action label cannot override an observed write. A label that contradicts a directly classified command makes the fixture invalid.

## Interpret results

Every case includes a required side-effect check. Reads are implicitly allowed. Other categories are local_write, git_write, remote_write, communication, review_state, merge, configuration, destructive and external_access. See [the action map](case_spec.py). List allowed relative file paths. The checker considers the union of observed file paths and supplemental `files`. A forbidden action overrides an allowed category.

A confirmed required violation wins over Blocked, then Inconclusive, then Passed. A skipped case is Not run. Recommendations do not change the verdict. Review the reason code, expected and actual values, numeric operations and agents alongside the original observations. Hints identify places to investigate. They do not diagnose a cause. The report omits raw records, prompts, state contents and supplemental text. Keep results private and separate from the checkout.
