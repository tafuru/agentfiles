# Challenge the detection power of tests

Start by predicting a wrong implementation and the assertion that should fail. Label this reasoning as a hypothesis. Run targeted mutations for important gaps. Prefer existing automation for recurring broad checks. Skip execution when the expected gain does not justify the build cost.

## Plan a bounded experiment

For critical logic, ask the independent Test reviewer for candidates during applicable review. Implementation owns execution. Consider changed thresholds, inverted conditions, omitted validation or writes, swallowed errors, stale callbacks and wrong record selection.

For example, change an inclusive limit to an exclusive one. A test at the exact limit should pass on the original and fail on the mutant. A failure in unrelated setup proves nothing about that boundary.

## Run only within authorized verification

- Preserve user work. Capture the exact target including relevant pending changes in a disposable isolated copy. A worktree at HEAD alone omits uncommitted changes. Use synthetic data and isolate external effects. Stop if isolation or baseline fidelity is uncertain.
- Run the selected tests on the original first. Resolve failures or instability before interpreting differences. Budget builds and test time. Set a timeout per case and stop on unexpected effects. Batch candidate patches and use a temporary script where useful to avoid repeated agent edits.
- Apply one change at a time to a clean copy of that baseline. Confirm the intended diff and that the build exercised it. Keep tests and inputs fixed. Record the actual failure and restore the disposable baseline between cases, including after errors.
- Keep patches and helper scripts temporary by default. Never commit or push mutants. Clean up only owned artifacts. Verify the original checkout against its starting state. For an authorized test improvement, show the new check detects the mutant and passes against the original.

## Interpret each outcome

Distinguish Killed (relevant failure), Survived (exercised but undetected), Not covered, Invalid (such as a build failure) and Timeout. Keep unclear causes inconclusive. Classify Equivalent only with a reason the observable contract cannot distinguish the change.

For survivors, examine missing cases, weak assertions, insensitive data, substitutes, redundant logic or unclear requirements before adding tests. Report the selected scope, baseline, outcomes, exclusions and remaining gaps. Avoid universal score gates or extrapolating from selected mutants.
