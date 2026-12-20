# Maintain documentation across revisions

## Select the scope

- For a routine change, follow affected behaviors to entry points, linked instructions, examples and translations. Search for the previous terms and values, including in pages the patch leaves untouched.
- For a major refactor, cover the entire affected feature or subsystem. Check diagrams, dependencies, ownership and migration instructions even if public behavior is stable.
- For a major release, repository migration or preparation for public access, review the entire documentation set. Respect an explicitly narrower request and report any remaining coverage gap.
- For a requested audit, use the specified scope. Report findings without edits unless changes are also requested.

## Reconcile the set

Inventory the entry points, current contracts, decisions, generated pages and versioned or historical material. Compare feature by feature with accepted requirements, actual behavior and tests. During a migration, inspect accessible tracker discussions for missing decisions. Then try to answer the same questions from the checkout alone. Identify unavailable sources and unresolved gaps. Do not infer approval from implementation alone.

Keep a canonical description for each current rule. Update the source for generated content and check the result. Preserve intentional versions, decision history and release records. When consolidating or retiring pages within scope, check incoming links and destinations first. Preserve useful anchors or redirects where needed. Flag unrelated cleanup separately.

Use the [documentation review](documentation-review.md) for affected outcomes. Report coverage, contradictions, missing knowledge, reader impact and concrete remedies. Keep the distinction between findings and completed repairs.
