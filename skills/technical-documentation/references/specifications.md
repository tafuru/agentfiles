# Write a durable specification

Describe what someone can rely on at a supported boundary. State the applicable version or configuration if it affects the result. Group related rules by behavior. A short section in an existing document often suffices. For a new page, use the project's format or the [specification template](../assets/specification.md).

For each material rule, identify the starting state, trigger and observable outcome. Specify units, inclusive limits, defaults, precedence and exceptions where they affect decisions. Cover invalid input, cancellation, retries, compatibility or recovery when relevant. Express a stable contract without coupling it to incidental implementation details.

For example, “Reject duplicate names” leaves readers guessing what survives. A complete rule might read “If the name already exists, the import fails before any entries change. After reopening the collection, the previous entries are still available.” Verify the project's actual rule before adopting any example.

Separate agreed requirements from delivery status. For a partial rollout, state which behavior is available and under what conditions. Distinguish planned behavior from current guarantees. Keep open options in the proposal or issue. If tests contradict the agreed contract, describe the conflict and determine whether the implementation or specification needs correction.
