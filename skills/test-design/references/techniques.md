# Match techniques to faults

Start with a concrete counterexample. Combine techniques when each reveals something different. Prefer existing tools. If a technique is impractical, give a feasible substitute and state what it misses. A choice of technique alone does not authorize new dependencies.

| Risk | Candidate technique |
| --- | --- |
| Input classes or thresholds | Equivalence partitioning for representatives, boundary values just below, at and above limits |
| Rules interact | Decision tables for conditions and outcomes |
| Behavior depends on history | State transitions for legal and invalid steps, model-based testing for longer sequences against a reference model |
| Many configurations | Pairwise coverage plus known higher-order interactions |
| An invariant may break across inputs | Property-based testing with generated examples |
| Malformed input | Fuzzing with safety and rejection criteria |
| Failure during an operation | Fault injection at meaningful transitions |
| Producer and consumer diverge | Contract testing using supported versions and failure responses |
| Two implementations disagree | Differential testing, allowing intended differences and checking disagreements against the specification |
| Exact answers vary | Metamorphic testing using an agreed relationship across transformed inputs |
| Interleavings threaten an invariant | Model checking of a bounded design, then tests against the implementation |
| Assertions may miss a critical defect | Targeted mutation testing to challenge detection |
| Important interactions are poorly understood | Exploratory testing with a goal and reproducible observations |

A passing sample cannot establish all combinations. Avoid treating an existing implementation, a model or a coverage score as an unquestioned oracle.
