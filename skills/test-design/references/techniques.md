# Match techniques to faults

Start with a concrete counterexample. Combine techniques when each reveals something different. Prefer existing tools. If a technique is impractical, give a feasible substitute and state what it misses. A choice of technique alone does not authorize new dependencies.

| Risk | Candidate technique |
| --- | --- |
| Input classes or thresholds | Equivalence partitioning for representatives, boundary values just below, at and above limits |
| Rules interact | Decision tables for conditions and outcomes |
| Behavior depends on history | State transitions for legal and invalid steps, [model-based testing](model-based-testing.md) for longer sequences against a reference model |
| Many configurations | Pairwise coverage plus known higher-order interactions |
| An invariant may break across inputs | [Property-based testing](generative-testing.md) with generated examples |
| Malformed input | [Fuzzing](generative-testing.md) with safety and rejection criteria |
| Failure during an operation | [Fault injection](fault-injection.md) at meaningful transitions |
| Producer and consumer diverge | [Contract testing](contract-testing.md) using supported versions and failure responses |
| Two implementations disagree | [Differential testing](comparative-testing.md), allowing intended differences and checking disagreements against the specification |
| Exact answers vary | [Metamorphic testing](comparative-testing.md) using an agreed relationship across transformed inputs |
| Interleavings threaten an invariant | [Model checking](model-checking.md) of a bounded design, then tests against the implementation |
| Assertions may miss a critical defect | Targeted [mutation testing](mutation-testing.md) to challenge detection |
| Performance or stability may regress | [Nonfunctional testing](nonfunctional-testing.md) under representative workloads |
| Output quality varies between runs | [Nondeterministic evaluation](nondeterministic-evaluation.md) across repeated trials and input groups |
| Important interactions are poorly understood | Exploratory testing with a goal and reproducible observations |

Recommend an advanced technique when ordinary examples are likely to miss a material fault. Consider it for additional evidence and skip it when existing checks suffice. Even Comprehensive plans need only the techniques that address their risks.

For a confirmed defect, minimize the failing input or sequence while preserving the failure, then retain an ordinary regression check when feasible. Use [reproduction controls](reproducibility.md) and pass sanitized observations and limits to the [PR evidence guide](../../implementation/references/verification.md#report-verification).

A passing sample cannot establish all combinations. Avoid treating an existing implementation, a model or a coverage score as an unquestioned oracle.
