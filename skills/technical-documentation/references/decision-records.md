# Record an architecture decision

An ADR explains one consequential choice and why it made sense under the constraints at the time. Use `codebase-design` to assess an open design question. When the choice is settled, record it without reopening the debate. For advice or a draft alone, keep the result in the conversation.

## Find the right record

Read the project's instructions, decision index, template and related records first. Follow its language, paths, filenames, metadata, status terms and approval process. Reuse a decision that already covers the case. For a new record, check for an available identifier before writing and keep any index in sync.

Where the project has no convention, use [the short template](../assets/adr.md) in `docs/adr/adr-NNNN-short-title.md` with the next available four-digit number. Omit unknown dates and unused sections. Include authors, internal codes or front matter only when useful or required.

## Explain the choice

- Describe the problem, constraints and evidence that shaped the choice. Summarize the decisive facts locally so a reader can understand the record without the issue, PR, chat or Git history.
- State the choice, its scope and the reason it fits. Compare only alternatives actually considered against the same constraints. Omit undocumented alternatives. Never invent people, approvals, dates or test results to fill the template.
- Explain the benefit and the costs or limitations accepted. Include migration effects or conditions for reconsideration when relevant. Keep current guarantees in the specification and detailed measurements in the research report. Link to them when useful.

## Preserve the history

Use the following states when the project has no process of its own.

| State | When to use it |
| --- | --- |
| Proposed | A choice is under consideration. A recommendation or existing implementation alone does not establish acceptance. |
| Accepted | An explicit agreement or the project's decision process confirms the choice. Use the actual decision date if known. |
| Rejected | The proposal was explicitly declined. Preserve the reason. |
| Superseded | An accepted successor replaces the decision. Link both records to each other. |
| Deprecated | The decision was retired without a replacement. Explain why. |

Correct typos or clarify wording in place when the meaning stays the same. For a changed decision, create a successor and preserve the original reasoning. A proposed or rejected replacement leaves the accepted record in force. When the successor is accepted, update the previous status, both links, the index and affected current documentation together. Respect stricter project rules for immutable records.
