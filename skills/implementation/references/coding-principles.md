# Keep the change easy to inspect

- Use local vocabulary and names that expose units, ownership and intent. Reduce branching by separating decisions from effects. Explain non-obvious constraints or invariants in comments.
- Prefer types that make invalid combinations difficult to create. Validate external representations once where they enter the system. Keep state changes close to their owner.
- Share a rule when its callers must change together. Similar code serving different policies may evolve independently. Before adding an interface, name the current caller, dependency or test that benefits.
- Check the standard library, project helpers and existing dependencies first. Weigh ongoing cost, compatibility and maintenance before introducing a package.
- Inspect repeated work, unnecessary copies and unbounded growth on important paths. Use comparable measurements before claiming a performance improvement.
