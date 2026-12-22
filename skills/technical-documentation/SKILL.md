---
name: technical-documentation
description: Write, revise, translate or audit repository documentation, including design documents, READMEs, specifications, architecture decision records (ADRs), research reports and user guides. Assess documentation impact and check the documentation gate. For English wording alone, consult the style reference directly.
---

# Technical documentation

A reader with only the current checkout should be able to understand the agreed behavior and important design decisions. Keep the reasoning needed to maintain the project in the repository, even when issue links and history are available.

## Match the task

Identify the reader, task, version, source of truth and relevant project conventions. Respect the requested scope. Advice, drafts and audits alone authorize no repository edits or publication. For a targeted lookup from another skill, read only the requested reference and return to that task.

| Need | Guidance |
| --- | --- |
| Decide what must survive and where to record it | [Documentation strategy](references/documentation-strategy.md) |
| Organize an explanation or procedure for a specific reader | [Writing principles](references/writing-principles.md) |
| Write or translate public artifacts in US English by default | [English style](references/english-style.md) |
| Resolve competing names or translate technical terms | [Terminology](references/terminology.md) |
| Maintain the README, contribution guide, changelog or security policy | [Project documentation](references/project-documentation.md) |
| Describe agreed behavior, boundaries and exceptions | [Specifications](references/specifications.md) |
| Explain system structure or feature design | [Architecture and design](references/architecture-and-design.md) |
| Draft, record, review or supersede an ADR | [Decision records](references/decision-records.md) |
| Teach a first task, solve a problem, specify values or explain concepts | [User documentation](references/user-documentation.md) |
| Preserve dated evidence, limitations and recommendations | [Research reports](references/research-reports.md) |
| Verify a change or assess merge readiness | [Documentation review](references/documentation-review.md) |
| Reconcile stale pages or plan a wider audit | [Maintenance](references/maintenance.md) |

## Make the smallest durable update

Use the project's language, filenames, templates and organization where specified. Keep conversation and progress updates in the user's preferred language. Reuse an authoritative section before adding a page. Bundled templates are starting points only. Omit unused sections and drafting comments.

Compare decisions, tests, implementation and existing text. Distinguish intended behavior from observed results and future plans. Resolve contradictions from the evidence or surface the specific open question. Avoid silently changing a requirement to fit the code.

Check affected claims, instructions and links using the review guide. Report the outcome, relevant evidence and unresolved gaps. An author's check cannot substitute for required independent review.
