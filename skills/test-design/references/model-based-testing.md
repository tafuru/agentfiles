# Compare a running implementation with a model

Use a transition table for simple flows. Generate sequences when history, retries or delayed events affect outcomes. Without a connection to production behavior, report a model exercise only.

## Define the comparison

1. Describe abstract state, commands, preconditions, transitions, postconditions and invariants from agreed rules. Check the model independently against known traces. Share command types if useful, but keep validation and transition logic independent of production code.
2. Connect a thin adapter to the actual implementation. Translate commands to supported calls and project observations into comparable state, outputs and side effects. Control external dependencies where needed. State which real interactions those substitutes omit.
3. Generate legal sequences and deliberate invalid steps with specified rejection, ignore or error behavior. Include completion, timeout, duplication, reordering and restart events. Compare at agreed observation points. Allow permitted alternatives during asynchronous work and bound waits for settled results.

For example, start A, cancel A, start B, then deliver A's completion. If canceled work must stay inactive, verify B remains active and A produced no committed file. A UI snapshot alone cannot establish the latter.

## Evaluate coverage

Track relevant states, transitions, adjacent transition pairs, invalid commands and invariant checks. Prioritize missed paths by consequence. Keep the seed, event schedule, first divergence and reduced replayable trace. Preserve prerequisites when shrinking. Recheck both model and adapter when the specification changes. Report unmodeled state and schedules explicitly.
