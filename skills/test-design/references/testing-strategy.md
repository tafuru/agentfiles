# Select checks by risk

Choose the cheapest test that would detect a plausible wrong result at a supported boundary. Add a wider check when the risk depends on real integration. Classify mixed changes by behavior, even when they share a file.

| Change | First step | Additional evidence when relevant |
| --- | --- | --- |
| Coverage of existing behavior only | Derive expectations from the contract and run against the unchanged implementation. A passing result is appropriate. | If the result conflicts with the contract, report the discrepancy. Keep product changes outside this task. |
| New or changed business rule | Write a failing example at a boundary value or state transition | Include nearby valid and invalid cases. |
| Defect | Reproduce the reported failure before applying a fix | Prefer an automated regression test. For device-only failures capture conditions and a repeatable manual check. |
| Change to persistence behavior, stored formats or migration requirements | Start with a failing check using representative old or nonempty data | Exercise the real storage adapter, reopen, interrupt, retry and check for loss or duplication. |
| Public contract change | Specify the expected caller-visible result in a failing contract test | Check compatibility with existing clients, formats, error responses or versions. |
| Behavior-preserving refactor | Run existing checks first. Fill meaningful gaps with passing characterization tests before moving code. | Compare the same outputs afterward. Avoid encoding incidental details or known defects as new requirements. |
| Interaction change | Exercise the relevant state transition and visible result | Use the UI for focus, navigation, permissions and actual input. Apply test-first rules to underlying logic. |
| Appearance only | Inspect the rendered change | Compare affected sizes, languages, accessibility settings and states. Keep assertions independent of irrelevant pixels. |
| Throwaway prototype | Verify the hypothesis directly | Tests are optional for disposable code. Reassess before shipping it. |
| Prose only | Check affected links, examples and claims | Skip the application test suite unless executable behavior or project policy requires it. |

## Choose the boundary

- Use unit tests for deterministic policy, calculations or transitions. Use integration tests for interactions between real components, storage, serialization and resource ownership.
- Use end-to-end tests for essential workflows spanning systems and UI tests for behavior that depends on the rendered interface. A large scenario rarely needs every boundary case repeated through the UI.
- Prefer real local collaborators. Replace uncontrollable services, clocks or expensive external actions with controllable substitutes. Assert outcomes. Assert interactions only when the interaction itself is the contract.
- Derive expected values from the requirement or an independent example. Include a case that distinguishes correct behavior from a likely shortcut. A count alone cannot prove identity or order.
- Use coverage to locate untested decisions. Honor existing targets. Avoid tests that merely execute a line or reproduce the implementation's formula.

Use contract checks at a provider or consumer boundary for compatibility, visual comparisons for rendering, and manual or exploratory checks for device-specific behavior or uncertain interactions. Choose by fault and cost. Avoid fixed ratios across test levels.

For example, drive cancellation timings through state tests, verify partial files through the real storage adapter, and use one representative UI interaction to check that the button reaches the operation. Each level detects a different failure.
