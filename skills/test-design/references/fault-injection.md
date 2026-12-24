# Verify behavior across a failure

Use a stub for a simple error branch. Control timing with a fake or test adapter when ordering matters. Use real disposable storage and an isolated process for durability claims. Skip disruptive methods when a smaller check observes the same fault.

## Choose the interruption point

Pair a credible failure with a meaningful boundary. Consider disconnection, delayed events, failed writes, restart, resource limits, revoked permissions, clock changes or unavailable dependencies. Interrupt before work, during it, around commit, before acknowledgment or during recovery. Combine failures only where the second exposes a distinct risk.

For example, commit an order to a local test service, lose its acknowledgment, then retry with the same request ID. Confirm the first commit and missing acknowledgment independently. Under an idempotency guarantee, verify one durable order, the correct client outcome and no duplicate downstream action. A stub that fails before committing misses this case.

## Verify recovery

Use synthetic fixtures, bounded retries, a deadline and cleanup on every exit. Simulate quota failures without filling a shared disk. Never disrupt live services or user data. Check that the intended fault actually fired at the chosen point. Otherwise report the gap.

Observe error reporting, partial state, unrelated records, resource release, restart, retry and return to normal operation. Record the trigger, timeline, injection evidence and final observations. State which real failure modes the simulation leaves open.
