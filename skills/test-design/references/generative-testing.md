# Generate cases that can disprove a claim

Keep explicit examples for known limits. Generate additional cases when the input space is too diverse to enumerate. Skip generation for a small domain that can be checked directly.

## Choose a property

Derive the relation and its preconditions from the specification. Candidates include round trips, idempotence, invariants, commuting independent operations, monotonicity, conservation of elements and determinism under fixed conditions. Identify a plausible counterexample before writing a generator.

For example, after saving and reopening a valid collection, compare IDs, order and values against the original plus any specified normalization. Include duplicates where allowed. A pair of mutually incorrect converters can round-trip, so also check an independently authored fixture.

## Exercise rejection and recovery

Use bounded fuzz cases for malformed or extreme inputs. Start from small synthetic valid examples and vary missing fields, encoding, truncation, type, length or nesting. Isolate the subject and cap time and resource use. Distinguish permitted input from required rejection. Check the outcome, prior state and ability to process the next valid input. A crash-free parser that silently discards records still fails.

## Check the generator

Mix representative and boundary cases deliberately. Inspect the distribution of accepted and discarded samples. A property can pass vacuously if almost every input is filtered out. Record the generator version, seed, budget, exercised classes and failed claim. Shrink while preserving the relevant input class and failure, manually if necessary. Replay the reduced input directly. Sampling leaves unvisited cases open.
