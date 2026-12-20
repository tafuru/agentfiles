# Testing agentfiles

Run these commands from the repository root with Bash and Python 3. The tests use the Python standard library.

## Check installation

```sh
./test-install.sh
```

Expect `OK`. The script uses a temporary home directory to test installation, conflict handling, repeated runs, and removal. It also checks links to skill resources and validates the [routing cases](route_cases.tsv).

## Check skill selection

Generate the Japanese requests without the answer key.

```sh
python3 tests/routing.py --prompts
```

Give a fresh Codex session the output, the [shared instructions](../codex/AGENTS.md), and the names and paths of the [available skills](../skills/). Let it read the relevant skills and references. Keep the answer key out of the session. Ask for plans only, with no file changes or external actions.

Save the response outside the checkout and score it.

```sh
python3 tests/routing.py --score /path/to/answers.txt
```

The scorer checks the first skill, required and forbidden skills, and planned changes. A slash separates acceptable first choices. The `ref:` prefix means the plan only consults a reference. Missing or duplicate answers fail.

The script runs offline. It evaluates the plans without checking execution order or running the proposed actions.
