---
name: requirements-discovery
description: Clarify requirements, challenge assumptions, and identify acceptance criteria one decision at a time. Use when the user wants to explore requirements or an unresolved choice affects behavior, scope, or compatibility. Check for missing edge cases and verifiable quality criteria before design. Skip purely editorial corrections.
---

# Requirements discovery

Help the user decide what a change should do and how they will know it works. Stay within the requested scope. A discussion alone authorizes no edits, publication, or implementation.

## Start with the evidence

Read the relevant conversation, project guidance, decisions, code, and tests as available. Preserve earlier choices. Distinguish current behavior from requested behavior and from your own proposals. If sources disagree, explain the specific conflict.

## Match discovery to risk

Apply relevant project criteria alongside these defaults. No project configuration is required. Assess impact before design, even when the requested change looks small. Reassess as evidence changes. Use the [discovery checklist](references/discovery-checklist.md) at the appropriate depth.

- **Minimal** — For a clear local change, check only affected boundaries. Resolve ordinary, reversible details from project conventions.
- **Standard** — For a typical feature, scan all 16 areas for relevance and explore the applicable ones.
- **Comprehensive** — For substantial risk or complex interactions, also check combinations across components and obtain independent requirements review. Escalate for credible data loss, security or financial harm, complex asynchronous recovery, breaking external contracts, risky migrations or consequential nondeterministic output.

Define [observable quality criteria](references/discovery-checklist.md#define-observable-quality-criteria) for material constraints at any depth. Skip the checklist for a purely editorial correction.

## Classify material findings

- **Requirement** — Derive a verifiable acceptance criterion from an agreed rule.
- **Assumption** — State the basis for a low-impact, reversible inference. Keep it distinct from agreed behavior.
- **Out of scope** — Cite the agreement or constraint that excludes the case. Silence alone cannot justify exclusion.
- **Open question** — Identify the unresolved choice and what it blocks. Hold dependent implementation until resolved.

Never infer permission for deletion or irreversible changes. Ask about unsettled risks to data, security, privacy, payments, compatibility, significant user-visible behavior, scope changes and external contracts.

If a technical fact would settle an open question, use `investigation` for that fact within the consultation scope. Separate what is feasible from what the user prefers. Ask about the remaining choice.

## Ask only what changes the outcome

Pick the open decision that most affects the remaining choices. Prefer a concrete user scenario over an abstract technical preference.

- Briefly explain the consequence, recommend an option with a reason, and mention any meaningful trade-off.
- Ask **one question at a time** by default. Wait for the answer before advancing dependent decisions. Follow the user's preferred pace if they request a different format.
- Reassess after each reply. Drop questions made irrelevant by the answer. Revisit an agreement only if new evidence changes its consequences.
- If the user wants a recommendation without questions, give it and identify material assumptions. Keep deferred decisions open.

## Review Comprehensive requirements

Before finalizing Comprehensive requirements, send a fresh `requirements-reviewer` a [discovery brief](../code-review/references/reviewers.md#brief-for-each-reviewer) with the proposed outcomes, evidence, constraints and classifications. Follow the [reviewer dispatch and fallback guidance](../code-review/references/reviewers.md#dispatch-settings) for this role alone. Request a read-only check for omissions, consequential assumptions, unsupported exclusions and unresolved blockers. Give the reviewer no other reviews or preferred verdict.

Resolve findings against evidence and bring remaining choices back one at a time. Recheck material revisions independently. If independent review is unavailable, disclose the gap and keep dependent work pending. This check neither triggers nor replaces design or patch review.

## Close the discussion

Stop when the requested decision is clear or the user asks to wrap up. For a small decision, a short recap is enough. For a feature, capture verifiable outcomes in the [requirements summary](references/requirements-summary.md). For a requested issue draft or publication, pass that scope to `github-workflow` for the title, language, template and delivery.

For a new feature, constraint or exception, identify the agreed rule and its [durable home](../technical-documentation/references/documentation-strategy.md). Flag any important decision that would otherwise survive only in the discussion or issue. During consultation, include this in the recap without editing files.

Keep the recap in the conversation unless the user requests another deliverable. Drafting an issue and publishing it are separate actions. Continue with any next step the user already requested when its prerequisites are clear.
