# agentfiles

Shared Codex instructions, skills, and review agents for GitHub projects. Describe a task in plain language, and Codex uses the [shared instructions](codex/AGENTS.md) to choose a [skill](skills/).

**Review the instructions before installing.** They apply across projects. Public issues, pull requests, and documentation default to US English.

## Install

Clone this repository to a stable location. From the repository root, run these commands in Bash.

```sh
./install.sh --check
./install.sh
```

The installer stops on conflicts without overwriting files. It links `AGENTS.md` and the [review agents](codex/agents/) into your Codex home (`$CODEX_HOME`, default `~/.codex`). All Codex homes share the skill links in `~/.agents/skills/`.

## Try it

In a new Codex session, ask for an issue draft.

> Help me define acceptance criteria for a bug report. Ask one question at a time, then draft the issue without posting it.

To set your preferred chat language, add it to `AGENTS.local.md` in your Codex home. The installer leaves this optional file untouched.

## Update or uninstall

The links point to this checkout, so review changes before pulling. Rerun `./install.sh` to link new skills or agents.

Run `./install.sh --uninstall` before moving or deleting the checkout or renaming a skill or agent. It removes only matching links, including the shared skill links.

[Testing guide](tests/README.md) · [Third-party license for gh-skill](licenses/cli.txt)
