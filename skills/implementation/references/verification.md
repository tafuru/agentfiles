# Verify the final change

Use the project's documented commands and required checks. Start with affected tests, then expand to related integration or UI checks, build, static analysis and broader suites according to scope and risk.

- Compare against the original baseline. Distinguish new failures, confirmed pre-existing failures, intermittent results, blocked checks and checks never attempted. Keep initial failure evidence after a rerun.
- Check the actual working tree, including staged and untracked changes. Inspect for accidental edits, generated artifacts, overly broad formatting, diagnostic suppression and weakened assertions.
- Match acceptance criteria to observed results. A successful build cannot establish UI behavior. CI that never started provides no test results.
- After a correction, rerun affected checks on the final version. Follow project rules for independent review and re-review. Report missing review explicitly when required.
- Keep the handoff brief. State the outcome, commands or manual observations, failures and remaining uncertainty. Avoid claiming complete verification when a material check was skipped.

## Pass evidence between skills

When work changes hands, keep a short, sanitized summary with the task. Use the smallest detail that lets the recipient decide what is still needed.

- **Plan** — Link the criterion and risk to a check, expected result and required conditions. Identify deferred checks.
- **Observation** — Give the tested revision or exact working state, relevant inputs, configuration, dependencies, method, [result](#report-verification) and supporting evidence. Retain earlier failures and the scope of each retry.
- **Decision** — State what the evidence covers, remaining gaps, impact and next check. Keep review verdicts, external effects and authority to act separate.

Before relying on a result, compare the current target, requirements, affected paths and conditions with the original observation. A matching commit alone is insufficient. Keep the original revision and explain any reuse. Repeat only affected checks within scope, plus all required gates. A partial retry covers only the observed subset. Hold dependent delivery when required evidence is missing, stale or inconclusive.

After an interrupted write or paid operation, inspect the exact destination or receipt within existing permissions before assessing what the attempt established. If confirmed, continue from that state. If uncertain, report the gap and withhold repetition. Even confirmed absence requires a safe retry and applicable authority. Never reuse a consumed one-time approval.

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
