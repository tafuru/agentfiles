# Make ownership and order explicit

Identify who starts, owns and cancels each task. Identify who can commit a result and when the result expires.

- Keep shared mutations within the project's synchronization model. Recheck assumptions after suspension. Avoid blocking the UI or holding a lock across unrelated slow work.
- Handle repeated starts, cancellation, late completions and shutdown. Cancellation can arrive after an operation has already produced a result. Prevent stale work from overwriting newer state.
- Release handles, subscriptions, locks and temporary resources on success, failure and cancellation. Limit queued work when producers can outrun consumers.
- Reproduce the risky order with controlled scheduling, events or a test clock. For example, start A then B, complete B then A, and verify that the newer result remains visible. Avoid relying on sleep durations.
