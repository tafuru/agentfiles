# Deliver findings and preserve useful evidence

Lead with the answer and its scope. Support material claims with direct sources or reproducible observations. Distinguish evidence, inference and recommendation. Include failed approaches that affect the decision. For an unresolved cause, give the remaining explanations, what lost support and the smallest useful next check.

## Choose the destination

Follow the requested destination and project conventions. An investigation alone returns findings in the conversation. Recommend a durable record when warranted. Write or publish only within the authorized task.

- **Issue** — summarize the question, evidence against the acceptance criteria, remaining uncertainty and next action. Use `github-workflow` for requested creation or updates. A decision to investigate further may be a valid outcome if the agreed criteria allow it.
- **PR** — explain the final change, relevant evidence and remaining limitations. Keep the experiment history elsewhere.
- **Research report** — preserve expensive or reusable work, significant negative results, rejected options, recurring failures, cross-cutting constraints and baselines. Follow the [report guide](../../technical-documentation/references/research-reports.md). A reusable benchmark may also warrant a versioned script or fixture.
- **ADR or specification** — record an accepted consequential choice with its rationale in an ADR. Maintain current behavior and constraints in the specification. Link the research and the decision where useful. A recommendation alone creates no agreement.

Prefer a short existing section when sufficient. Keep large or sensitive raw data out of Git. Preserve reproducible inputs or generation instructions, safe aggregates and limitations. Ensure the checkout retains essential knowledge even without the tracker.
