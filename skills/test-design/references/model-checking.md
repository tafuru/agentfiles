# Explore a design before relying on it

Use a manual transition review for simple states. For risky interleavings, explore a small finite model mechanically. Consider a dedicated checker when the property or scheduling assumptions warrant it. Tool choice alone says nothing about completeness.

## Model the risk

Define initial states, variables, enabled transitions and environmental assumptions. Keep separate steps wherever another actor can intervene. Include failure and recovery. Check that important states are reachable so a guarantee cannot pass merely because its trigger never occurs.

For example, model two workers claiming one job. Separate checking availability from claiming ownership. Explore both workers checking before either commits. Assert mutual exclusion after every step. Combining the check and claim into one transition assumes the very atomicity at issue.

## Match the search to the property

- For safety, enumerate enabled successors from initial states, track distinct states and keep a predecessor trace. Check invariants and distinguish deadlocks from intended terminal states.
- For recoverability, check whether a recovery path exists from each relevant failure state. Existence alone cannot establish eventual recovery on every allowed execution.
- For liveness, define progress and fairness assumptions. Check for stalls and infinite cycles that can postpone progress under those assumptions. A depth cutoff cannot establish unbounded progress.

Report manual inspection, bounded search, exhaustive finite exploration or a proof with its assumptions accurately. Record model revision, property, bounds, explored states, cutoffs and counterexamples. Mark interrupted searches incomplete. Validate counterexamples against the design, correct real defects and replay feasible traces against the implementation. Model results leave implementation conformance open.
