# Assessing design impact

Separate the impact of a choice from the evidence that settles it. A costly migration remains consequential even if the user already selected it.

## Find the cost of getting it wrong

1. **Reach.** Identify affected callers, existing installations, data owners, external consumers and maintainers. Count changed behaviors rather than files.
2. **Reversibility.** Imagine reverting after real use. Would rolling back the code suffice? Would records need repair, clients need coordination or users need to recover lost information?
3. **Future constraints.** Identify commitments to support a format, vendor, trust boundary, cost model or service level. Which later choices become impractical?

Choose the highest level justified by an actual consequence. An important effect on a single user can outweigh a mechanical change across dozens of files. No numerical score is required.

| Area | Often local or structural | Evidence of a consequential choice |
| --- | --- | --- |
| Boundaries and architecture | Move internal logic behind an existing interface | Change ownership across independently deployed systems or overturn an accepted ADR |
| Persistence and contracts | Rebuild a disposable index or adapt an internal representation | Migrate authoritative data, break existing clients or commit to a published file format |
| Dependencies and operations | Swap an isolated helper with a straightforward fallback | Adopt a provider that holds user data, introduces ongoing charges or makes distribution harder to reverse |
| Security and privacy | Reorganize checks while preserving policy | Widen access, cross a trust boundary, change retention or transmit previously local data |
| Resource constraints | Tune an internal limit within measured budgets | Drop device support or materially change availability, latency or memory guarantees |

## Decide what remains open

- Look for an explicit user choice, an agreed requirement, an accepted ADR or a binding project constraint covering the actual trade-off. Existing code tells you what happens today. A draft, an earlier suggestion or silence alone cannot settle a new commitment.
- If sources conflict, isolate the new consequence. For example, approval for offline caching does not decide whether a copy survives account deletion. Check the applicable policy before raising a question.
- If evidence is incomplete, inspect the smallest relevant caller, fixture or document. If the impact is still uncertain, describe the uncertainty. Do not assume an irreversible action is safe.
- Ask about the outcome the user values. Offer a recommended option with its cost. Avoid asking the user to pick an implementation detail they have already delegated.
- When an existing ADR covers the choice, cite it. If a new decision supersedes it, follow the project's process for preserving decision history. For a structural change, a short rationale in the requested deliverable usually suffices.
