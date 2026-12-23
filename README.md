# agentfiles

Shared Codex instructions, skills, and review agents for GitHub projects. Describe a task in plain language, and Codex uses the [shared instructions](codex/AGENTS.md) to choose a [skill](skills/).

**Review the instructions before installing.** They apply across projects. Public issues, pull requests, and documentation default to US English.

## Install

Clone this repository to a stable location. From the repository root, run these commands in Bash with `shasum` available.

```sh
./install.sh --check
./install.sh
```

The installer stops on conflicts without overwriting files. In your Codex home (`$CODEX_HOME`, default `~/.codex`), it links `AGENTS.md` and copies the [review agents](codex/agents/) into `agents/` as regular files so Codex can load them. All Codex homes share the skill links in `~/.agents/skills/`.

## Try it

In a new Codex session, ask for an issue draft.

> Help me define acceptance criteria for a bug report. Ask one question at a time, then draft the issue without posting it.

To set your preferred chat language, add it to `AGENTS.local.md` in your Codex home. The installer leaves this optional file untouched.

## Update or uninstall

Review changes before pulling. Rerun `./install.sh` after pulling to refresh agent copies, migrate agent links from this checkout, and link new skills.

Avoid editing agent files while the installer runs. Each copy has a hidden `.NAME.toml.agentfiles` receipt with its source path and SHA-256 hash. If a copy or receipt conflicts, back up both files if present and move them out of `agents/` before reinstalling.

Run `./install.sh --uninstall` before moving or deleting the checkout or renaming a skill or agent. It removes matching links and unchanged agent copies with valid receipts. Local edits are preserved.

[Testing guide](tests/README.md) · [Third-party license for gh-skill](licenses/cli.txt)
