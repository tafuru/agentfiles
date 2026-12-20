# Handle review feedback

Read the relevant thread, any newer replies, the original and current diff, applicable requirements and project rules. Check whether a finding still applies. Do not assume that an outdated thread is resolved or that a requested change is correct.

- **Confirmed defect.** Explain the triggering case, impact and focused correction.
- **Different interpretation.** Compare the proposed behavior with the requirement. If the requirement leaves a material choice open, isolate that choice before changing behavior.
- **Already addressed.** Locate the current fix and its evidence. Avoid duplicate work.
- **Optional suggestion.** Explain the trade-off and keep unrelated improvements separate.

## Apply requested fixes

Use `technical-documentation` for repository documentation and `implementation` for logic or tests. Use both for mixed changes. After repository fixes, rerun relevant tests and other affected checks, then repeat `code-review` on the updated scope. For a correction to the hosted title or description alone, follow [PR writing](pull-request-writing.md) and the [metadata checks](pull-request-management.md) for the requested fields only.

If delivery is authorized, follow [PR management](pull-request-management.md) to update and verify the same PR. A request to fix files alone authorizes no push, PR edit, reply or thread resolution.

## Respond within scope

Distinguish preparing a reply, publishing it, resolving a thread and submitting a formal review. Only take actions covered by the request and repository policy. In a reply, identify the specific resolution, supporting evidence or reason for retaining the current approach. Address the correct thread and verify its current state after a write. Keep open concerns visible. Independent local review does not grant GitHub approval.
