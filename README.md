# agentfiles

My personal Codex setup for GitHub projects. Describe a task in plain language, and Codex uses the [shared instructions](codex/AGENTS.md) to choose a [skill](skills/).

**Review the instructions before installing.** They apply across projects. By default, Codex chats in Japanese and writes public issues, pull requests, and documentation in English.

## Install

Clone the repository to a stable location. From its root, use Bash to check for conflicts, then install.

```sh
./install.sh --check
./install.sh
```

The installer creates symlinks and stops on conflicts without overwriting files. Instructions go in `${CODEX_HOME:-$HOME/.codex}/AGENTS.md`. If you use multiple `CODEX_HOME` directories with the same `HOME`, they share the skill links in `~/.agents/skills/`.

In a new Codex session, try asking for an issue draft.

> Help me define acceptance criteria for a bug report. Ask one question at a time, then draft the issue without posting it.

## Update or uninstall

The links point to this checkout, so review changes before pulling. Rerun `./install.sh` to link new skills.

Run `./install.sh --uninstall` before moving or deleting the checkout or renaming a skill. It removes only matching links, including the shared skill links.

[Testing guide](tests/README.md) · Third-party licenses for [gh-skill](licenses/cli.txt) and [create-architectural-decision-record](licenses/awesome-copilot.txt)
