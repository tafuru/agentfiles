# Compare outputs and relationships

Use direct expected values when they are clear. For complex results, define what differences matter before examining outputs. Keep known examples as independent checks.

## Differential testing

For a refactor, replacement or optimization, replay identical inputs against isolated baselines under comparable conditions. Include visible side effects. Specify intended changes and choose exact equality, allowed normalization, agreed tolerance, membership with multiplicities, ranking or a quality rubric as appropriate.

For example, compare an old and new importer on the same saved collection. Ignore generated timestamps only if irrelevant. Sorting results could hide a lost ordering guarantee. Resolve differences against the specification. Agreement can hide a shared bug.

## Metamorphic testing

When a complete answer is difficult to predict, define an input transformation, its preconditions and the required relation between outputs. Check the relation on known examples and choose transformations that would expose a plausible defect.

For example, adding an AND filter to a complete search over a fixed snapshot cannot add matches. Compare identities. A paginated top ten may gain previously hidden entries, so the relation need not hold for a single page. Include a known positive match to catch an implementation that always returns nothing.

For either method, retain versions, paired inputs, comparison rules, observed differences and a reduced reproducer. Separate hard constraints from [statistical tendencies](nondeterministic-evaluation.md). Report incomparable conditions and what the comparison cannot detect.
