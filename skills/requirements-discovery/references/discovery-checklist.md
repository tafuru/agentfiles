# Finding gaps in a proposal

Trace one realistic use from the initial state through the action to the result. Then vary the condition most likely to change what the user expects. These prompts guide investigation. Avoid turning them into a questionnaire.

| When the change affects | Look for a concrete consequence |
| --- | --- |
| User experience | What does someone see on first use, while waiting, and after leaving and returning? Can they undo the action? |
| Accessibility and language | Can someone complete the same task with assistive technology, larger text, or a longer translation? |
| Input and permissions | Who can perform this operation on which resource? What if access expires before a queued operation runs, or the input is invalid? |
| Privacy and data integrity | Which fields are needed for what purpose? Who receives them? What survives opt-out, replacement or deletion in logs, caches, backups or derived data? |
| Failure and recovery | Interrupt the operation midway, then retry. Could a partial result, duplicate, or inconsistent state remain? |
| Compatibility | Which older clients and data must still work? What happens if an upgrade stops midway or a previous version encounters newly written data? |
| Performance | Which realistic volume, resource limit, or connection condition would make the task unusable? |
| Testability | What plausible wrong result would still pass the proposed check? Choose a starting state that exposes it. |
| Maintenance | Which other clients, examples, or documents depend on this behavior? Does the decision need a durable rationale? |

For example, a test that imports into an empty collection cannot establish that existing entries are preserved. Try a collection containing both a matching entry and an unrelated entry. If existing policy settles how to handle duplicates, use that policy. Otherwise ask about the outcome the user expects.
