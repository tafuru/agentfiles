# Compare alternatives fairly

## Before measuring

Define the decision, baseline, realistic workload and independent unit of comparison. Select the primary outcome, tolerable regressions and quality constraints before seeing results. Record the time and cost budget. Keep exploratory findings distinct from the original success criteria.

For example, a parallel build may finish earlier while consuming more runner minutes. Measure elapsed time and total billed or observed runner time separately. Label estimates. A faster failing build is not a successful comparison.

## Run the comparison

- Start with a small pilot. Verify equivalent outputs or quality on the same inputs before interpreting speed.
- Record hardware, operating system, revisions, dependencies, settings, input selection and commands. Use reproducible fixtures or describe how to regenerate representative inputs safely.
- Separate cold and warm starts. Account for cache state, warm-up, background activity and thermal effects. Alternate or randomize order where useful. Isolate the changed variable and record unavoidable differences.
- Repeat under comparable conditions. Choose repetitions by variability, practical importance and budget. A single run is preliminary. Preserve failures, timeouts, cancellations and memory limits alongside successful runs.

## Interpret

Report units, attempts and successful sample counts per condition. Show representative values and spread, absolute differences and important trade-offs. State any exclusions and their effect. Keep failure rates visible when reporting latency among successes. Avoid broad claims from a narrow workload. Use [statistical analysis](statistical-analysis.md) when noise or decision impact warrants it.
