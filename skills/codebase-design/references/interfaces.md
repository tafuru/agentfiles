# Interfaces and test boundaries

Use project terminology in the deliverable. Map it to these concepts when evaluating a design or choosing a test.

| Concept | Practical question |
| --- | --- |
| Module | Which unit owns this behavior and the rules that must hold as its state changes? |
| Interface | What must callers know about inputs, results, ordering, side effects and failures? |
| Depth | How much complexity can the unit handle without requiring callers to understand it? |
| Seam | Where can a caller observe a meaningful result or control a dependency through a supported interface? |
| Adapter | Where should an external protocol or data format be translated into the project's own terms? |
| Leverage | Which guarantees can many callers or tests rely on through a small contract? |
| Locality | If one policy changes, how many independent places need to change with it? |

## Finding an observable seam

Name the behavior, initial state, action and observable outcome. For each proposed seam, say what it detects and which risk remains outside it. Prefer evidence that survives internal restructuring.

For example, an importer promises to preserve saved entries after cancellation. Start with a saved entry, cancel a replacement, then reopen the collection through its supported read interface. This reveals partial writes that a success flag or mock call count could miss. A test using an in-memory adapter cannot verify survival after process restart. Use the real storage boundary for that guarantee when it matters.
