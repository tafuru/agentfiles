# Debugging

Define the expected behavior and a concrete failure signal. Capture the version, environment, starting state, inputs, and sequence of actions. Use synthetic data and a disposable environment for anything that could send messages, charge money, or change shared state.

## Reproduce the failure

- For a repeatable failure, verify the original sequence first. Remove one step or dependency at a time until you have the smallest case that still fails.
- For an intermittent failure, record failures per attempt under comparable conditions. Keep a passing trace and a failing trace. Compare timing, event order, and shared state at the first point where they diverge. Instrumentation can change timing.

For a regression, use `git-workflow` to inspect history between known good and bad revisions. Reproduce on either side of a suspected change where feasible. Treat correlation with a commit as a lead until the mechanism is clear.

For duplicate receipts, route mail to a local sink. Submit one test order, simulate a lost response after the server accepts it, and count requests, queued jobs, and deliveries. Compare with a normal response.

## Leave the workspace intact

Check for existing edits before adding diagnostics. Isolate temporary changes and remove only what you added. Report the reproduction steps, observed frequency, and earliest confirmed divergence. If reproduction failed, describe the conditions tested. For a requested fix, hand the evidence to `implementation` and verify a regression check on the failing and corrected versions.
