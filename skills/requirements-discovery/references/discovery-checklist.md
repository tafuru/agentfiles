# Finding gaps in a proposal

Trace one realistic use from the initial state through the action to the result. Then vary the condition most likely to change what the user expects. These prompts guide investigation. Avoid turning them into a questionnaire.

| When the change affects | Look for a concrete consequence |
| --- | --- |
| User experience | What does someone see on first use, while waiting, and after leaving and returning? Can they undo the action? |
| Accessibility and language | Can someone complete the same task with assistive technology, larger text, or a longer translation? |
| Input and permissions | Who controls the input? What can it change? What should happen when access is denied or the input is invalid? |
| Privacy and data integrity | What survives a replacement or deletion in logs, caches, backups, or derived data? What could be lost? |
| Failure and recovery | Interrupt the operation midway, then retry. Could a partial result, duplicate, or inconsistent state remain? |
| Compatibility | What happens to existing data or clients when old and new versions meet? Can users recover if migration fails? |
| Performance | Which realistic volume, resource limit, or connection condition would make the task unusable? |
| Testability | What plausible wrong result would still pass the proposed check? Choose a starting state that exposes it. |
| Maintenance | Which other clients, examples, or documents depend on this behavior? Does the decision need a durable rationale? |

For example, a test that imports into an empty collection cannot establish that existing entries are preserved. Try a collection containing both a matching entry and an unrelated entry. If existing policy settles how to handle duplicates, use that policy. Otherwise ask about the outcome the user expects.
