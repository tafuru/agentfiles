# Work through one behavior at a time

1. Name the behavior, initial state, action and expected outcome. Choose a boundary accessible to a caller. Resolve ordinary choices from the code and existing tests.
2. **Red.** Write the smallest check for that behavior and run it against the unchanged implementation. Verify that the observed failure demonstrates the missing behavior. A broken fixture, unavailable service or unrelated build error gives no such evidence.
3. **Green.** Make the smallest general change that satisfies the contract. Run the same check. Avoid special-casing the fixture or changing expectations solely to match the implementation.
4. **Refactor.** With the check passing, simplify the affected code if useful. Rerun the focused check and relevant neighbors. Repeat for the next behavior.

If the new check already passes, investigate the premise, setup or coverage gap before changing production code. If the contract genuinely changed, explain which requirement invalidates an old expectation and retain coverage of unaffected cases.

For an intermittent failure, capture the original evidence and control the ordering or state that triggers it. A successful retry leaves the earlier failure unexplained. If reproduction remains unavailable, distinguish a plausible cause from a demonstrated one.
