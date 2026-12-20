# Check how a change affects personal data

Compare the old and proposed flow for the affected fields. Identify why each is needed, where it comes from, who receives it and when each copy expires. Include derived identifiers and diagnostics when they can reveal user activity.

## Limit collection and sharing

Prefer the smallest payload and shortest retention consistent with the agreed behavior. Check defaults and previously saved preferences. An existing permission to store data locally does not establish permission to send it elsewhere. Check the agreed policy before changing recipients, purpose or retention. If a choice remains open, pause only the affected path.

For optional sharing, exercise both allowed and disabled states. Inspect the actual destination and payload with an isolated receiver and synthetic records. Change the preference while work is queued, retry offline work after reconnecting and check that the current policy still holds.

## Verify deletion and recovery

Start with two distinct records. Trace the targeted record through primary storage, indexes, caches, logs, synced copies and backups as applicable. Check what must disappear, what may remain, who can still access it and for how long.

Delete in an isolated fixture. Reopen the store and exercise relevant sync, reindex or restore paths. Verify that removed data stays removed under the agreed policy and unrelated data remains accessible. Test interrupted cleanup and retry where partial removal is possible.

State any retention exceptions and unverified destinations explicitly. Disappearance from a screen cannot establish that a server or backup erased its copy.
