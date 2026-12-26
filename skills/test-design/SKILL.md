---
name: test-design
description: Plan how to verify behavior and quality criteria, choose test levels and techniques, or assess whether existing checks suffice. Use for test strategy advice and before implementing behavior changes. Leave coding and execution to implementation, failure diagnosis to investigation and patch review to code-review.
---

# Test design

Start from agreed behavior, project constraints and existing checks. Identify a plausible wrong result that could escape them. Use `requirements-discovery` for unsettled outcomes. Advice and planning alone authorize no edits, execution or publication.

## Choose the depth

Assess each behavior by consequence and difficulty of verification. Reconsider the discovery level in light of actual dependencies and observability. A simple requirement can hide complex recovery. Skip this process for purely editorial changes.

- **Minimal** — For a local change with a single readily observable outcome, name the affected boundary, a check and the expected outcome.
- **Standard** — For an ordinary feature, fix or several related outcomes (such as filtering and restoring order), map every acceptance criterion to evidence. Cover relevant boundaries, failures, regressions and quality constraints.
- **Comprehensive** — For severe consequences, difficult observations or interacting risks such as migration, concurrent recovery or variable model quality, also examine combinations and failure sequences systematically. Require independent Test review before dependent implementation.

Minimal and Standard add no review requirement. Preserve all applicable design and patch reviews.

## Build a working Testing Contract

Keep the plan proportional in the current work. Skip standalone files and separate user sign-off unless the project requires them. Reuse existing design sections when helpful.

1. Set scope and exclusions. For each relevant criterion, connect the fault and impact to the [least costly effective test level](references/testing-strategy.md). Explain what a wider check adds. Project policy owns CI schedules, platforms and thresholds.
2. Select [techniques and cases](references/techniques.md) that expose those faults. Open only the guides for the selected techniques. Choose the first behavior to test. Use agreed workloads, environments and limits for nonfunctional checks. Leave unresolved targets open.
3. Define the initial data, action, observable result and oracle (the independent basis for deciding correctness). Specify [controls for variable inputs and timing](references/reproducibility.md) where needed. If a simple rule requires a UI to observe, consider a [better seam](../codebase-design/references/interfaces.md#choose-the-smallest-useful-abstraction) with `codebase-design` before introducing abstractions.
4. Specify the evidence needed and what will remain unverified. Keep reusable guarantees and reproduction steps in tests or canonical project guidance during authorized implementation.

## Budget the checks

Separate the need for evidence, when to collect it and whether it must block merging. Recommend a focused PR check where it detects the fault. Leave recurring, release and merge policy to the project. A performance claim needs comparable measurements with the PR. For deferred checks, record the reason, remaining exposure and next verification point.

Within authorized work, prefer existing tools, standard libraries and current dependencies. Consider a small temporary script before adding tooling, unless a dedicated tool materially reduces complexity. Check provenance, isolation, permissions and cost even for temporary installs. Follow project rules for lasting dependencies, assess production impact and confirm consequential additions. Change CI only within scope.

Bound runtime, CPU, memory, storage, parallelism, API and runner charges, and agent work. Check authorization for costs and external data transfers separately. Require explicit authorization for production load tests. If constrained, narrow or split the check and report what the substitute misses. Investigate instability before interpreting results.

## Decide when coverage is sufficient

For each material risk, name a wrong implementation the proposed checks would catch. Challenge boundaries, interruption and recovery, real integration and unchanged guarantees. Favor checks that survive internal refactoring. Reuse adequate existing tests and explain the coverage. Before removing or weakening a check, show what still catches its faults.

Stop adding cases when they only repeat existing detection at extra cost. Record minor gaps. For moderate uncertainty, identify affected outcomes and alternative checks. Hold dependent work for major gaps until resolved or explicitly decided within project rules. Never waive a required check.

## Review and hand off

For Comprehensive work, give a fresh `test-reviewer` the fixed plan, requirements, constraints and relevant tests. Use the [dispatch and fallback rules](../code-review/references/reviewers.md#dispatch-settings) for Test alone when no broader design review applies. Ask for Pass, Blocked or Unverified with evidence. Have the reviewer derive missed faults independently, challenge oracles, mock fidelity, overlap and cost, and identify remaining gaps.

Reuse a passing independent Test review during design only if it covered the same plan, risks and assumptions. A design approval alone is insufficient. Recheck material changes independently. If independent review is missing, blocked or inconclusive, report the gap and hold affected implementation. Continue unrelated authorized work. This review cannot replace patch review.

For requested implementation, [hand off the plan](../implementation/references/verification.md#pass-evidence-between-skills) to `implementation` for test-first work and execution. Identify any applicable earlier observations separately. Reassess coverage when the change reveals new risks.
