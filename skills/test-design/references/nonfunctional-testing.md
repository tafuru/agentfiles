# Design performance and stability checks

Start with a quality criterion, a representative workload and a failure that would affect users. Skip broad load exercises for a localized question a benchmark can answer. Use [benchmarking guidance](../../investigation/references/benchmarking.md) for comparable runs and interpretation.

| Question | Experiment |
| --- | --- |
| Did a specific operation regress? | Benchmark before and after with equivalent results. |
| Can the service sustain normal demand? | Load test a realistic mix of operations and concurrency. |
| How does it react to a surge? | Spike the arrival rate briefly and observe backlog and recovery. |
| How does it degrade beyond normal demand? | Stress in controlled steps within safety limits, then return to normal. |
| Does state accumulate over time? | Soak under sustained use and track drift. |
| How does cost grow? | Vary volume or concurrency separately to measure scaling. |
| What demand still meets the target? | Find the highest tested capacity meeting the agreed criteria and report the tested range. |
| Are resources reclaimed? | Measure CPU use and peak memory or storage, then check what remains after completion and cancellation. |

Use isolated workloads with agreed ceilings and stop conditions. Verify output correctness and quality before claiming speedups. Match hardware, OS, build, input, settings, dependencies and cache conditions. Separate cold starts from warm runs. Bound duration, request rate, parallelism and cost.

For example, repeat open, cancel and reopen cycles on a fixed dataset. Compare settled memory and outstanding jobs at equivalent idle points. A single peak cannot establish a leak. Check that the final reopen still returns all records.

Report workload, samples, spread, throughput, errors, peaks and recovery as relevant. Use tail percentiles only with adequate observations. Compare against agreed budgets and baseline variation. Label noisy runs inconclusive. A small PR sample cannot establish long-term stability. Coordinate material resource risks with the Performance reviewer under existing review rules.
