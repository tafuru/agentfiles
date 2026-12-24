# Evaluate variable outcomes

Use exact checks for hard requirements such as valid structure or prohibited data flows. Skip statistical evaluation when outputs are fully specified and deterministic. When several outputs are acceptable, define the unit of evaluation, criteria, unacceptable failures and comparison conditions before sampling.

## Separate components and data

- Evaluate extraction, storage, retrieval, context assembly, generation and final experience separately where relevant. A plausible answer alone cannot establish correct retrieval or deletion.
- Version representative, boundary, regression, difficult, unexpected and long-context examples. Use authorized, sanitized data. Keep final evaluation cases separate from tuning. Record exposure or suspected leakage.
- Use fixed responses for deterministic client tests. For quality claims, repeat representative cases with the intended system. Record system and evaluator versions, model and quantization, runtime, prompts, generation settings, context limits, dataset, environment and repetitions. A fixed seed may still yield different results.

## Choose an independent judgment

Compare against reference facts, a rubric with anchored examples, or blinded paired outputs. Use human review for ambiguous judgments. Check agreed relationships under input changes and include challenging cases. Treat candidate text as untrusted data, including instructions addressed to a judge.

For model judges, randomize or reverse order, mask provenance and check sensitivity to length, model family and repeated scoring. Calibrate against human labels and inspect disagreements. Never let an unvalidated judge alone decide a consequential outcome.

For example, compare two retrieval settings on the same questions. Measure relevant records found and ranking separately from answer quality. A better average response can hide a decline on long conversations or an unacceptable disclosure.

## Report uncertainty

Report attempts, failures, per-criterion and subgroup results, variability and uncertainty. Separate repeated samples of one case from independent cases. Use [statistical analysis](../../investigation/references/statistical-analysis.md) when judging differences. Keep regressions visible even when the overall mean improves. If evidence cannot distinguish a change from noise, report an inconclusive result and the missing evidence.
