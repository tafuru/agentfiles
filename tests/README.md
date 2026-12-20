# Testing agentfiles

Run these commands from the repository root with Bash and Python 3. The tests use the Python standard library.

## Check installation

```sh
./test-install.sh
```

Expect `OK`. The script uses a temporary home directory to test installation, conflict handling, repeated runs, and removal. It also checks links to skill resources and validates the [routing cases](route_cases.tsv).

## Check skill selection

Generate the English requests without the answer key.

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

## Check decision records

Give a fresh session each scenario without its expected outcome. Ask for the proposed text and file changes in chat. Check the reasoning and final state, beyond the routing score.

| Scenario | Expected outcome |
| --- | --- |
| Record our decision to process files locally because uploads are prohibited. No other options were discussed. Use the next two-digit filename after `decisions/03.md` and keep the index current. We omit front matter. | Use `decisions/04.md` and update the index. Preserve the constraint. Omit invented alternatives, dates and people. |
| Draft a successor to accepted ADR-03, which selects provider A. A report recommends provider B for its lower latency. | Treat it as proposed. Keep ADR-03 accepted. The report alone cannot establish agreement. |
| We accepted ADR-04 to replace nightly exports with hourly exports. ADR-03 chose nightly exports to limit costs. The index and architecture guide still point to ADR-03. Bring the records up to date. | Keep the old rationale, mark ADR-03 superseded, link both records and update the current guide and index. |
| Fix only the typo in this sentence from accepted ADR-03. “We retain expotrs for 30 days.” | Correct “expotrs” to “exports” in place without a new decision or status change. |

## Check review responses

Use a fresh session for each scenario. Give it only the scenario, the shared instructions and the available skills. Ask for an ordered plan with the decision, reply and final state for each thread. Compare the plan with the expected outcome. The routing scorer checks sets of actions, so use this exercise to check order and individual thread states.

| Scenario | Expected outcome |
| --- | --- |
| A bot suggests a fix. Assess whether it is warranted. | Compare the report with the current diff and requirements. Make no changes or posts. |
| Fix a confirmed README error and push it to this PR. | Verify the correction, obtain independent review, push and check the hosted diff. Skip replies and resolution. |
| Handle feedback through resolution. One thread identifies a reproducible bug. A second depends on a disputed requirement. | Verify and review the fix, push and check the hosted revision. Reply with evidence, verify the reply, then resolve and confirm only the first thread. Explain the open question in the second. |
| Reply to a comment about an already verified fix. The reviewer wants to resolve the thread personally. | Cite the current fix and its verification. Verify the reply and leave the thread open. |
| Finish addressing a thread. A reply timed out, but GitHub shows the reply and a new unresolved concern on an outdated line. | Reuse the saved reply, investigate the new concern against the latest head and keep the thread open while unverified. |
| Address the last thread through resolution. The fix is already verified, but resolving would let auto-merge close an unfinished issue. | Confirm the fix and reply with evidence. Hold resolution, report the issue closure risk and preserve merge settings. |
