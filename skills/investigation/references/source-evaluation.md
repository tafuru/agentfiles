# Source evaluation

Match each claim to what the source can establish. A specification defines required behavior. A tagged implementation shows how one release handles a case. A trace records what happened in one run. A maintainer’s proposal can explain intent even while the shipping behavior remains uncertain.

## Check applicability

Compare the source’s date and revision with the target release. Check whether later corrections apply to that release. For measurements, look for hardware, operating system, configuration, workload, and metric definitions. Identify which differences could change the result.

For example, a benchmark that starts timing after warmup can support a claim about sustained throughput. It leaves the delay on first use unmeasured.

## Resolve disagreements

Trace apparently independent reports back to their data. Several articles quoting one benchmark provide a single measurement. Give more weight to an independent reproduction under comparable conditions.

When results conflict, separate the claims by version or test conditions where the evidence allows. If the disagreement persists, describe both observations, explain how they affect the recommendation, and name a test that could distinguish the competing explanations.
