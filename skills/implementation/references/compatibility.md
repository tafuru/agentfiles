# Change a contract without losing existing data

Identify the affected callers, readers, writers and stored versions. Establish the supported combinations from the project contract. Distinguish an intentional breaking change from an accidental one. Resolve an unclear support cutoff before dropping compatibility.

## Exercise the affected combinations

| Situation | Evidence to collect |
| --- | --- |
| New reader, old data | Load a representative fixture from a supported earlier version. Check identity, relationships, defaults and meaning after saving and reopening. |
| Old reader, new data | If coexistence or downgrade is supported, test the older reader and any supported write back. Check that new fields survive where required. Otherwise identify how the rollout prevents incompatible writes. |
| Client and service updated separately | Exercise supported combinations in rollout order. Compare caller-visible values, omitted fields, errors and retry behavior. A successful status alone can hide a changed default. |

Use synthetic fixtures with nonempty values and unrelated records. Prefer an actual older client or a fixture produced with its serializer. Document what a substitute cannot establish.

## Prove that recovery works

For a migration, keep a recoverable source until the result is verified. Interrupt an isolated migration after a partial write, reopen, retry and repeat it. Check record identities and values for loss, duplication or unintended changes. Counts alone can hide overwritten records.

Before writing a new format, identify the last point where reverting the code still works. If versions overlap, deploy compatible readers before enabling new writes where practical.

If an older version cannot read or safely update the new format, plan how to stop incompatible writers and restore service. Exercise recovery on a disposable copy. For backup recovery, make a change after the snapshot, restore and replay or reconcile later writes, then verify the change survived exactly once. If recovery would lose committed data, flag the loss and resolve the recovery plan before rollout. Report any path you could not verify.

Record changed guarantees, rollout constraints and recovery steps in the relevant project documentation. A test plan grants no permission to migrate or restore live data.
