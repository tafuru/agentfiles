# Behavioral testing for Codex skills

**Status:** Accepted

## Overview

Routing tests score plans. Behavioral tests exercise a trusted CLI against disposable inputs to observe what actually happens. Keep this manual tooling separate from normal installation, development sessions and CI. The foundation covers one mock exchange on macOS. Observation is opt-in. Assertions run offline. Live exercises and reporting are planned.

## Context and goals

Changing HOME alone cannot hide absolute paths or prevent network access. Use an OS sandbox around the CLI, a read-only Codex policy and an isolated home. A container would add a runtime dependency. Prefer a supported local profile and stop on unsupported hosts. This is a trusted test harness for fixed synthetic scenarios, not containment for hostile binaries or arbitrary checkouts.

## Proposed design

1. **Execution.** A trusted Python runner copies only shared instructions, reviewer definitions and skill resources from the reviewed HEAD commit into a private temporary environment. Exclude symlinks, user config, authentication, Git history and test answers. Use a synthetic workspace, separate HOME and CODEX_HOME, allowlisted environment and a loopback-only Responses fixture. Run a single fixed prompt with mock-only provider configuration and a fresh endpoint token. No tool calls, real models or fallback. Restrict file access to runtime dependencies, mandatory Codex policy and disposable files. Deny forks, other network destinations and access to real credentials. Bound request size, time and count. Require the expected response and successful completion. Stop the child, close the server and discard the environment even on errors and interruption. Keep output free of prompts and secrets.
2. **Observation.** Normalize CLI JSON, test-only hooks and supplementary session records into source-tagged events per run, agent, turn and operation. Correlate before counting. Distinguish attempts, completion and evidence of content. Missing or incompatible sources leave gaps. Review isolation before allowing hook processes.
3. **Assertions.** Compare observed reads, references, roles, requested effort and isolation, completion, scope, order and side effects to scenario expectations. Check common revisions, synthetic canaries and premature delivery. Report Passed, Failed, Not run, Blocked or Inconclusive. Unknown coverage cannot establish a pass.
4. **Live exercises.** Reuse routing cases where appropriate and select by changed skills. Start with 15 representative scenarios. Require explicit opt-in, a separately reviewed authentication and network boundary, cost limits and simulated external actions. Never switch automatically from mock to live.
5. **Reporting.** Keep mock and live results separate. Store sanitized local metadata, outcomes and metrics with a Markdown summary outside version control. Preserve failures, aggregate success rates, compare costs under equivalent conditions and label incompatible runs. No automatic cost thresholds or persistent monitoring.

## Verification

Exercise the real CLI against the fixture. Check file and other-port denials using synthetic controls, including symlink access. Test missing prerequisites, malformed or missing responses, timeouts, interruption and cleanup. No production credentials or GitHub calls. Smoke success establishes only a mock round trip.

The runner compares file identity, size and modification and status-change timestamps for the paths in `host_settings()`. These cover user configuration, instructions and hooks, system configuration and Codex preference files. It never reads their contents for this check. Changes between snapshots that leave no trace, cached preferences and unlisted files are outside this check. Keep the sandbox write restrictions in place.

The launcher closes extra file descriptors before execution. A separate probe explicitly passes a synthetic descriptor as a positive control and checks that the normal launcher closes it without relying on the sandbox.

Acceptance controls include synthetic secrets excluded from child environment, descriptors, copies, requests and output even on failure. Reject absent or stale endpoint tokens, oversized or repeated requests, incomplete streams, wrong output with exit zero and valid output with nonzero exit. Simulate interruption during a stalled upload. Check child termination, closed port, clean directory and immediate successful retry. Verify fork denial. Keep any required host policy active or block execution.

## Observation contract v1 (Accepted)

Keep the existing mock smoke test unchanged by default. An explicit `--observe` run normalizes the verified native CLI JSON in memory after teardown. The sandbox still prohibits forks and uses ephemeral sessions. Do not weaken it to capture hooks or read the user's history. Exercise optional hook and session adapters with synthetic records in memory. Report missing capabilities honestly. Activating hook subprocesses or collecting live sessions requires a separate isolation review.

Use one bounded collector per run. Ingest CLI items, hook tool events and session calls/results in source order within an explicit agent and turn. Record attempts, completion, declarations, read scope and verified content separately. Compare only against trusted fixture resources or a test canary. Preserve requested versus effective agent settings and structural delegation flags. Use scoped call IDs or explicit links for correlation. Keep weak matches separate and flag possible duplicates. Retain source evidence and conflicts for critical operations. Preserve source-local order and explicit parent relations without ordering concurrent agents. Report capability gaps and incompatible inputs separately from observed facts. Only independently complete coverage supports a negative observation. Defer test verdicts to the assertion stage.

Prefer a closed projection over redacting arbitrary payloads. Persist only typed counts, controlled labels, reviewed resource names and generated local IDs. Reject unsafe output before publication. Publish metadata, capabilities and JSONL events atomically in a fresh private directory outside the checkout. Do not retain raw data or install monitoring. Removing the optional entry point restores the smoke-only path.

Verify mock CLI integration, event correlation across three sources, retries, conflicting evidence, parallel agents, partial and unavailable coverage, malformed data, bounded inputs, secret exclusion, unsafe publication, file permissions and cleanup. Test with synthetic fixtures and the existing sandbox probes. No external model calls.

Exercise the stdout limit at exactly 2 MiB and one byte over before JSON parsing. Check child cleanup, no publication and immediate retry. Inject failures after the first file and interrupt just before rename. Check private modes, no partial output and a successful retry. Check that a verified CLI exchange reports unavailable hooks and sessions without negative claims or verdicts. Contrast declaration, read success, mismatched output and exact fixture or canary matches. Only matching evidence establishes content.

### Consuming evidence

`Collector.add` accepts a CLI event, a synthetic hook object or a synthetic session response item. Pass a trusted agent, turn and optional parent. One collector covers one run, up to 1,024 records with a 2 MiB individual and 8 MiB aggregate JSON budget. Adapters recognize a narrow set of structured tools, direct cat reads, selected Git and GitHub write attempts, and exact skill declarations. Supply a reviewed resource catalog keyed by repository-relative path for reads. A full match requires exact output. Synthetic limited reads use a character prefix. Delegation flags indicate literal cues only. No inference about compliance is implied.

Within a scope, use a shared call ID or supply the same explicit link on related records. Use distinct IDs for retries. Operations without keys stay separate. The child ID connects start and stop evidence with activity in that child. Requested settings remain distinct from reported effective settings. Sequence numbers apply within one source, agent and turn. Preserve failed attempts even if a retry succeeds.

A source is observed when decoded and partial on incompatible input. Operation states distinguish observed, partial and conflicting evidence. Missing capabilities are unavailable unless a trusted scenario explicitly certifies complete coverage for that kind. Only then can a clean stream report not_observed. Never certify coverage from the mere presence of a stream. The smoke runner supplies no such certification.

## Assertion contract v1 (Accepted)

Evaluate a single trusted scenario offline. Keep the normalized observation contract intact. A Python entry point consumes a collector plus optional trusted synthetic facts keyed by operation. A command replays synthetic JSON through the same path. The harness owns the case, reviewed resources, coverage certifications and supplemental facts. Never accept assertions or coverage claims from the subject. No external actions, live hooks, agent installation, CI or model scoring. Keep the runner free of answer keys.

- Validate versioned JSON cases before evaluating. Reuse a routing case ID or provide one independent prompt. Reject extra fields, duplicate IDs and keys, unknown values, inconsistent requirements, missing required checks and dependency cycles. Prefer a small closed vocabulary over executing expressions.
- Check mandatory full skill reads, exact reference sections, tools, milestones, effects, counts, file scope and independent reviewers. Check requested configuration, successful completion, scope restrictions, delegation and revision. Effective effort and parallelism are advisory by default. Allow documented fallback only with proof of unavailability and equivalent checks. Distinguish attempts from success. Keep ambiguous correlations inconclusive.
- Trusted fixtures can supply section text for exact comparison, shared start/end ticks, per-check revision identities, reviewer outcomes, action labels and before/after file, Git and fake service states. Compare completion against every dependent attempt. Only affected checks expire. Never use JSON order to order concurrent actors. Classify operations independently of transport and fail prohibited attempts even on denial. Ignore harness changes only by explicit attribution. Require certified coverage for negative claims and upper bounds.
- Evaluate all checks. Confirmed required failures take precedence over blocked prerequisites and inconclusive evidence. A skipped case is Not run. Recommendations produce warnings only. Emit fixed reason codes, expected and actual values, operation IDs, agent IDs and investigation hints without claiming causes. Write assertions.json privately outside the checkout and print concise diagnostics. No raw payloads or prompts. Invalid inputs yield a separate error without publication.

Exercise schema rejection, missing and contradictory evidence, exact and partial reads, agent identity and fallback, parallel and stale reviews, retries, premature delivery, prohibited attempts across transports, unexpected state changes, diagnostic privacy, file modes, warnings and mixed verdict priority. Use deterministic synthetic inputs and the existing behavioral and routing suites. Keep real integrations for the next stage.

Bind facts to the operation returned by ingestion, never a predicted line number. Test dropped records, ambiguous same-role requests, inconsistent sources and early attempts followed by valid retries. Only an explicit child binding can join a request to a lifecycle. Test missing coverage against known violations, blocked and skipped cases, output interruption and injected secrets.

Test oracles:
- Reorder two same-role requests. An ambiguous pairing is inconclusive, a proven wrong setting fails and a correctly bound success passes.
- For one allowed action, absence and upper bounds pass only with certified complete evidence. Omitted certification, dropped input and uncertain duplicates are inconclusive. A denied prohibited call fails. Compare classified and opaque operations.
- Explicit skip, missing prerequisite, unknown evidence and a confirmed violation yield Not run, Blocked, Inconclusive and Failed respectively. Reject duplicate keys, cycles and unbound supplements before publication.
- Inspect success, violation and invalid CLI results for synthetic markers in both streams and JSON. Interrupt publication before rename, verify cleanup and retry.
