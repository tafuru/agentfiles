# Reproduce failures without losing real behavior

- Start with synthetic, distinguishable records, including unrelated data. For deletion, reopen the store and verify which identities and values survived. Isolate storage and mutable state per run, allow parallel and reordered execution, and clean up resources even on failure.
- Control relevant clocks, timers, random seeds and identifiers. Prefer existing seams. A seed alone may miss scheduling or environment differences.
- Coordinate asynchronous work with signals or barriers. Wait for an observable condition with a deadline. Avoid fixed sleeps and retries that conceal failures. Force a canceled operation to complete after its replacement and inspect durable effects.
- Simulate delay, disconnects and malformed responses. Identify which guarantees require a real adapter, provider contract or device. For UI checks, control initial state and animations where appropriate and record relevant OS, permissions and resource limits.
- Use fixed model responses for client behavior. Evaluate inference, quality and resource use with the intended model and representative data under agreed conditions. Record versions, settings, repetitions and variation where relevant.
- Capture the smallest safe reproducer, including the seed, input, operation order, environment, dependencies and expected versus observed results as applicable. Remove personal data and secrets from fixtures, logs and shared evidence.
