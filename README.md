# agentfiles

Shared Codex instructions and skills for GitHub projects. Describe a task in plain language, and Codex uses the [shared instructions](codex/AGENTS.md) to choose a [skill](skills/).

**Review the instructions before installing.** They apply across projects. Public issues, pull requests, and documentation default to US English.

## Install

Clone the repository to a stable location. From its root, use Bash to check for conflicts, then install.

```sh
./install.sh --check
./install.sh
```

The installer stops on conflicts without overwriting files. It creates symlinks for `AGENTS.md` and each [review agent](codex/agents/) (`agents/*.toml`) relative to `${CODEX_HOME:-$HOME/.codex}`. Skills in `~/.agents/skills/` are shared across Codex homes.

The [review skill](skills/code-review/references/reviewers.md) selects roles and reasoning effort for each change. Reviewers are instructed to work read-only and inherit the parent session's permissions.

To set a preferred chat language, add it to `${CODEX_HOME:-$HOME/.codex}/AGENTS.local.md` outside the checkout. The shared instructions ask Codex to read this optional file. The installer leaves it untouched.

In a new Codex session, try asking for an issue draft.

> Help me define acceptance criteria for a bug report. Ask one question at a time, then draft the issue without posting it.

## Update or uninstall

The links point to this checkout, so review changes before pulling. Rerun `./install.sh` to link new skills or agents.

Use `technical-documentation` for architecture decision records (ADRs). Install and uninstall remove the old `create-architectural-decision-record` link only if it is broken and points to this checkout.

Run `./install.sh --uninstall` before moving or deleting the checkout or renaming a skill or agent. It removes only matching links, including the shared skill links.

[Testing guide](tests/README.md) · [Third-party license for gh-skill](licenses/cli.txt)
