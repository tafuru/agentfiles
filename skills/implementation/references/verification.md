# Verify the final change

Use the project's documented commands and required checks. Start with affected tests, then expand to related integration or UI checks, build, static analysis and broader suites according to scope and risk.

- Compare against the original baseline. Distinguish new failures, confirmed pre-existing failures, intermittent results, blocked checks and checks never attempted. Keep initial failure evidence after a rerun.
- Check the actual working tree, including staged and untracked changes. Inspect for accidental edits, generated artifacts, overly broad formatting, diagnostic suppression and weakened assertions.
- Match acceptance criteria to observed results. A successful build cannot establish UI behavior. CI that never started provides no test results.
- After a correction, rerun affected checks on the final version. Follow project rules for independent review and re-review. Report missing review explicitly when required.
- Keep the handoff brief. State the outcome, commands or manual observations, failures and remaining uncertainty. Avoid claiming complete verification when a material check was skipped.
