# Run local skill exercises

Use a trusted macOS checkout and a trusted native Codex CLI. Installation, regular development, CI and [mock smoke tests](../README.md#exercise-the-mock-cli) do not run a paid exercise. Use Python 3.11 or later, Git, Swift Command Line Tools and the same macOS sandbox as the smoke test. Review the checkout and [trust boundary](DESIGN.md#trust-boundaries) first.

## Choose the cases

Run the following commands from the repository root.

```sh
python3 -B tests/behavioral/live.py plan --all
python3 -B tests/behavioral/live.py plan --skill github-workflow
python3 -B tests/behavioral/live.py plan --changed-since origin/main
python3 -B tests/behavioral/live.py plan --case 6
```

Planning does not access Keychain or the network. The comparison uses the merge base with HEAD. Before a live run, commit changes under `skills`, `codex`, `tests/routing/cases` and `tests/behavioral`. Keep these directories clean and unchanged throughout the run. The runner checks the executable inputs against the planned revision before it consumes approval. It uses that revision’s sandbox profile for the version check, parent and all reviewers. Extra runtime files such as ignored Python modules can block a run. Shared changes select the full set. Skills include optional and reference-only routes. Run one case at a time. [The case table](DESIGN.md#cost-and-evidence) explains each target.

## Configure the local broker

Create a private file at `~/.config/agentfiles/behavioral.toml` with permissions `0600`. Use a dedicated API project and a generic password in the login keychain. The two identifiers in this example select the item. Use your own identifiers. Enter the key at the prompt on a trusted Mac. Avoid putting it on the command line, in the checkout, in chat or in the TOML file.

```sh
/usr/bin/security add-generic-password -s demo.exercises -a demo -T "" -w
```

Here is an example configuration for a small local trial.

```toml
[model]
name = "gpt-6.2-sol"
reasoning_effort = "medium"

[execution]
live_subagents = true
require_confirmation = true
parallelism = 1
retries = 0
max_seconds = 300
max_calls = 32
max_tokens = 100000
max_output_tokens = 2048

[budget]
monthly_usd = 5
case_usd = 1
warning_threshold = 0.8
count_ceiling_usd = 0

[credentials]
provider = "keychain"
service = "demo.exercises"
account = "demo"
```

Check your project's eligibility, [current standard text pricing](https://developers.openai.com/api/docs/pricing) and [input counting](https://developers.openai.com/api/docs/guides/token-counting) before approving. OpenAI [lists input counting as free](https://help.openai.com/en/articles/4936856-understanding-and-counting-tokens). Count requests still consume the local request allowance. Confirm the rate before using zero. Skip the run if charges are unknown. Confirm the standard global rates match the short-context entries in [the budget code](budget.py). Use no premium processing or extra services. Check your [project budget alerts](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform) separately. The local ledger accounts only for runs on this Mac sharing the same private state.

## Authorize one exercise

Review the selected resources for sensitive data before approving a run. The broker checks for common OpenAI and GitHub token formats and private key headers. A match in instructions, prompts, tool results or model responses stops the case and records `disclosure` without the matched text. A token-like substring in ordinary text can also stop a run. Other sensitive content can still reach the provider.

Start with case 6, then inspect the report before separately authorizing case 7. Review every destination, model, role and limit. Each approved case builds a fresh helper in a private directory. Compilation counts toward the case deadline. The broker removes the directory on exit and never reuses older binaries. Check the requester before allowing Keychain access. A locked keychain or declined request can block the run. Never grant general interpreters unrestricted access.

```sh
python3 -B tests/behavioral/live.py plan --case 6
python3 -B tests/behavioral/live.py run --case 6 --approve '<approval reference from the plan>'
```

The plan shows an illustrative estimate based on the operations in the scripted cases. It includes every participant, repeated history and counting fees. A warning means the example exceeds a configured limit. Actual transcripts and usage vary. The controller checks the measured input and reserves the maximum generation charge even when the estimate is lower.

Approval covers the listed case only, including any selected reviewers and all bounded count and generation requests. It expires 15 minutes after planning, even if the run is still in progress. The case timer includes preparation. Cleanup and private reporting can finish later. Review and approve a fresh plan for another attempt. The local provider rebuilds requests from reviewed shared instructions, role definitions, synthetic task data and tool interactions. It sends them only to the two listed OpenAI endpoints, using `store=false` for generations. Check the [API data controls](https://developers.openai.com/api/docs/guides/your-data) before sharing inputs. Local privacy controls cannot change provider retention.

## Interpret results

Inspect the terminal summary or the dated directory below `~/.local/state/agentfiles/behavioral/runs/`. Only typed records and aggregate diagnostics are saved. The English claim checks favor explicit evidence. For simulated delivery, the runner checks what happened and compares direct completion claims with the recorded state. It rejects quoted verdicts and labels for another role. Inconclusive can mean that a plan, record or answer used unrecognized phrasing, even when a human could judge it. The checks recognize a limited set of complete statements. They distinguish linking an issue from observing an existing link. They cannot assess general prose quality. Reports show the previous comparable revision and the changes in usage, time and settled cost. Incompatible runs stay out of the rate and cost comparison. Critical findings remain visible across the same case and mode. Use the [assertion guide](ASSERTIONS.md) to investigate failures. An interrupted run, including a failed final input check, cannot pass a case or its completion claim. A confirmed violation still takes priority. A later success with identical settings and revision flags instability. Compare the previous decisive result only when case, suite, client, model, effort and execution conditions match.

Usage under `~/.local/state/agentfiles/behavioral/usage/` is independent of reports. Leave this directory in place. The controller reserves the maximum generation amount before sending and accounts conservatively for counting requests. Outstanding holds reduce the available balance even if the process dies. If the provider reports inconsistent usage or fails to confirm the [standard service tier](https://developers.openai.com/api/reference/resources/responses/methods/create), the run stops and the original reservation stays in place. Cancellation prevents new dispatches once the lease is revoked. A request that was already dispatched may incur a charge. If a helper is still dispatching after a crash, a new run stops before consuming its approval. Check the provider's records after a disconnect. Do not retry automatically or remove ledger entries. Changing accounts, deleting state or using another machine can invalidate the local budget.
