# Shared Codex defaults

Before starting a task, read `${CODEX_HOME:-$HOME/.codex}/AGENTS.local.md` if it exists. Apply its personal preferences to conversation and progress updates. An explicit language request takes precedence. Otherwise, use the user's language when no preference is set.

Write public documentation, issues, pull requests, and review comments in US English unless the user or project specifies otherwise. Keep this choice independent of the conversation language.

## Working across projects

Follow the project's instructions, contribution guide, and accepted decisions. Select skills by intent and read the relevant `SKILL.md` without waiting for an explicit command. Prefer project-specific skills and references, even under different names. Use bundled ADR templates only when compatible with project conventions.

Use `git-workflow` when creating a branch, including for a new worktree. Unless the user or project specifies otherwise, match the intended PR type in `<type>/<short-description>` and omit tool prefixes such as `codex/`. Use native GitHub stacked PRs for dependent changes. Keep independent changes in separate PRs against the project base.

Keep advice, reviews, and text drafts read-only unless the user requests further action. Carry scope and required checks across handoffs without repeating actions. For a lookup such as an interface definition or writing rule, consult only the relevant reference.

## Review and delivery

Treat “check this PR” as a request for `code-review` unless the user asks for something narrower. Without a patch, use `technical-documentation` to check specifications against actual behavior and `investigation` for repository-wide audits.

Before implementing structural or consequential changes, use `codebase-design` to check whether a design document and independent design review are required. Design review does not replace patch review.

Before opening a PR or resubmitting a patch, obtain independent requirements and engineering reviews, including for documentation changes. Record changed requirements and consequential decisions in the same PR so readers can understand them without the original discussion.

Use `Codex <noreply@openai.com>` as the co-author identity for substantive changes authored by Codex. Follow the attribution rules in `git-workflow` for contributions and `github-workflow` for squash merges.

Check GitHub effects before and after a push. Use Conventional Commits titles. For new PRs, assign the authenticated user. Open as Ready when merge checks pass, or start as Draft and mark it Ready after verification. For authorized merges, prefer queued squash. Use direct squash only when no queue is configured and checks pass. Report unavailable skills, missing evidence, and what you verified. Hold delivery on unmet requirements. A merge request alone never authorizes bypass. Apply the approval exception in `github-workflow` only with explicit permission for that PR.
