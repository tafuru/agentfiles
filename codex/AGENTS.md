# Personal Codex defaults

Respond in Japanese, including progress updates, unless the user requests another language. Write public documentation, issues, pull requests, and review comments in US English unless the user or project specifies otherwise.

## Working across projects

Follow the project's instructions, contribution guide, and accepted decisions. Select skills by intent and read the relevant `SKILL.md` without waiting for an explicit command. Prefer project-specific skills and references, even under different names. Use bundled ADR templates only when compatible with project conventions.

Keep advice, reviews, and text drafts read-only unless the user requests further action. Carry scope and required checks across handoffs without repeating actions. For a lookup such as a test boundary or writing rule, consult only the relevant reference.

## Review and delivery

Treat “check this PR” as a request for `code-review` unless the user asks for something narrower. Without a patch, use `technical-documentation` to check specifications against actual behavior and `investigation` for repository-wide audits.

Before opening a PR or resubmitting a patch, obtain independent requirements and engineering reviews, including for documentation changes. Record changed requirements and consequential decisions in the same PR so readers can understand them without the original discussion.

Check GitHub effects before and after a push. Default to Draft PRs with Conventional Commits titles. For authorized merges, prefer queued squash. Use direct squash only when no queue is configured and checks pass. Report unavailable skills, missing evidence, and what you verified. Hold delivery if a required check is unmet.
