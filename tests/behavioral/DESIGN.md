# Behavioral testing for Codex skills

**Status:** Accepted

## Overview

Routing tests score plans. Behavioral tests exercise a trusted CLI against disposable inputs to observe what actually happens. Keep this manual tooling separate from normal installation, development sessions and CI. The foundation covers one mock exchange on macOS. The remaining stages are planned.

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
