# Verify the final change

Use the project's documented commands and required checks. Start with affected tests, then expand to related integration or UI checks, build, static analysis and broader suites according to scope and risk.

- Compare against the original baseline. Distinguish new failures, confirmed pre-existing failures, intermittent results, blocked checks and checks never attempted. Keep initial failure evidence after a rerun.
- Check the actual working tree, including staged and untracked changes. Inspect for accidental edits, generated artifacts, overly broad formatting, diagnostic suppression and weakened assertions.
- Match acceptance criteria to observed results. A successful build cannot establish UI behavior. CI that never started provides no test results.
- After a correction, rerun affected checks on the final version. Follow project rules for independent review and re-review. Report missing review explicitly when required.
- Keep the handoff brief. State the outcome, commands or manual observations, failures and remaining uncertainty. Avoid claiming complete verification when a material check was skipped.

## Report verification

For each material scenario, associate the method and outcome with the tested revision, relevant environment and evidence. For a blocked check, state the impact and next feasible verification step. Give a short observation for Minimal work. For Standard work, cover each criterion and identify gaps. For Comprehensive work, map criteria and risks, support each critical result with evidence and explain the impact and next action for remaining gaps.

| Result | Meaning |
| --- | --- |
| Passed | The observed result satisfied the criterion. |
| Failed | The observed result contradicted the criterion. |
| Not run | The check was not attempted. |
| Blocked | A prerequisite prevented verification. |
| Inconclusive | The check ran but could not establish a verdict. |

Use a focused test result, safe CI link, before and after observation, measurement with conditions or sanitized visual evidence. For a fix, include the original failure and current result where available. For model evaluations, include evaluation conditions, variation and limits. Remove sensitive data, credentials and private paths. Keep older evidence separate when the relevant behavior or environment changed.
