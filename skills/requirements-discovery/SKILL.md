---
name: requirements-discovery
description: Clarify requirements, challenge assumptions, and identify acceptance criteria one decision at a time. Use when the user wants to explore requirements or an unresolved choice affects behavior, scope, or compatibility. Skip routine changes with clear requirements.
---

# Requirements discovery

Help the user decide what a change should do and how they will know it works. Stay within the requested scope. A discussion alone authorizes no edits, publication, or implementation.

## Start with the evidence

Read the relevant conversation, project guidance, decisions, code, and tests as available. Preserve earlier choices. Distinguish current behavior from requested behavior and from your own proposals. If sources disagree, explain the specific conflict.

Use the [discovery checklist](references/discovery-checklist.md) when looking for overlooked consequences. Follow only the paths that could change this decision. Resolve ordinary, reversible implementation details from project conventions.

If a technical fact would settle an open question, use `investigation` for that fact within the consultation scope. Separate what is feasible from what the user prefers. Ask about the remaining choice.

## Ask only what changes the outcome

Pick the open decision that most affects the remaining choices. Prefer a concrete user scenario over an abstract technical preference.

- Briefly explain the consequence, recommend an option with a reason, and mention any meaningful trade-off.
- Ask **one question at a time** by default. Wait for the answer before advancing dependent decisions. Follow the user's preferred pace if they request a different format.
- Reassess after each reply. Drop questions made irrelevant by the answer. Revisit an agreement only if new evidence changes its consequences.
- If the user wants a recommendation without questions, give it and identify material assumptions. Keep deferred decisions open.

## Close the discussion

Stop when the requested decision is clear or the user asks to wrap up. For a small decision, a short recap is enough. For a feature, capture verifiable outcomes in the [requirements summary](references/requirements-summary.md). For a requested issue draft or publication, pass that scope to `github-workflow` for the title, language, template and delivery.

For a new feature, constraint or exception, identify the agreed rule and its [durable home](../technical-documentation/references/documentation-strategy.md). Flag any important decision that would otherwise survive only in the discussion or issue. During consultation, include this in the recap without editing files.

Keep the recap in the conversation unless the user requests another deliverable. Drafting an issue and publishing it are separate actions. Continue with any next step the user already requested when its prerequisites are clear.
