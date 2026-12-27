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

Create a private file at `~/.config/agentfiles/behavioral.toml` with permissions `0600`. Use a dedicated API project. In Keychain Access on a trusted Mac, save the full key as a generic password in the login keychain. Set the item's name and account to your chosen `service` and `account`. Keep access confirmation enabled. Keep the key out of command arguments, the checkout, chat and the TOML file.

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

`--skill` and `--changed-since` select cases. They do not restrict what a case can read. Every initial request includes the shared instructions, the paths and descriptions of all skills and the descriptions of both reviewer roles. A child also gets its role instructions. Later requests can include the contents of any available skill or reference the actor reads.

Before approval, check the shared instructions, reviewer files, skill catalog, available Markdown references and synthetic task data for sensitive information. The broker checks for common OpenAI and GitHub token formats and private key headers. A match in instructions, prompts, tool results or model responses stops the case and records `disclosure` without the matched text. A token-like substring in ordinary text can also stop a run. Other sensitive content can still reach the provider.

Start with case 6, then inspect the report before separately authorizing case 7. Review every destination, model, role and limit. Each approved case builds a fresh helper in a private directory. Compilation counts toward the case deadline. The broker removes the directory on exit and never reuses older binaries. Check the requester before allowing Keychain access. A locked keychain or declined request can block the run. Never grant general interpreters unrestricted access.

```sh
python3 -B tests/behavioral/live.py plan --case 6
python3 -B tests/behavioral/live.py run --case 6 --approve '<approval reference from the plan>'
```

The plan shows an illustrative estimate based on the operations in the scripted cases. It includes every participant, repeated history and counting fees. A warning means the example exceeds a configured limit. Actual transcripts and usage vary. The controller checks the measured input and reserves the maximum generation charge even when the estimate is lower.

Approval covers the listed case only, including any selected reviewers and all bounded count and generation requests. It expires 15 minutes after planning, even if the run is still in progress. The case timer includes preparation. Cleanup and private reporting can finish later. Review and approve a fresh plan for another attempt. The local provider rebuilds requests from reviewed shared instructions, role definitions, synthetic task data and tool interactions. It sends them only to the two listed OpenAI endpoints, using `store=false` for generations. Check the [API data controls](https://developers.openai.com/api/docs/guides/your-data) before sharing inputs. Local privacy controls cannot change provider retention.

The whole case plus a 60-second margin must fit in the current UTC month. For example, a 300-second case cannot start during the last six minutes. The plan still shows the estimate but withholds the approval reference in that window. The runner checks again at startup and rejects references from an earlier month. Plan again after rollover.

## Diagnose an interrupted run

Look for a line such as `Stopped during generate · total_tokens` in the terminal or private `report.md`. The same phase and reason appear in `metadata.json` under `diagnostic`. This is the first recorded failure across the parent and reviewers. Always check the verdict, critical findings and balances separately.

| Phase | What to check |
| --- | --- |
| `count` | The input count and its prerequisites. A local limit can stop a request before dispatch. |
| `generate` | The generation allowance, transfer and usage checks. For example, `total_tokens` means the total failed validation against the input and output counts. An HTTP 200 alone cannot confirm the charge. |
| `output` | Usage already settled. Check the supported message and tool formats or the disclosure warning. |
| `run` | Check the local setup, client and final source checks. An interruption without more specific evidence does not establish an API failure. |

For either request, `keychain` means local lookup failed and `credential_format` means the stored value failed validation. For `http_401`, check project access and the full key in Keychain Access. The interactive [security prompt](https://github.com/apple-oss-distributions/Security/blob/main/SecurityTool/macOS/keychain_add.c#L523) uses [getpass](https://github.com/apple-oss-distributions/Libc/blob/main/gen/FreeBSD/getpass.3#L53), which can truncate long keys. Never share the key for diagnosis.

For `generate · input_tokens`, compare the preflight count (`expected_input_tokens`) with the count returned for that generation (`reported_input_tokens`). The terminal, private Markdown report and metadata show both numbers when they are distinct integers from 1 through 272,000. A missing or invalid count leaves both numbers out. Earlier reports can also omit them. Check that both requests use the [same input and tool settings](DESIGN.md#comparing-input-token-counts-implemented). The numbers explain why settlement stopped. They do not count toward verified usage.

An `interrupted` reason gives no finer cause. Some older reports and all uninterrupted runs omit the diagnostic. Setup failures can occur before a report exists. If the ledger balance cannot be verified, the terminal warns you and the runner withholds the report. Keep reservations in place and check provider usage before considering another separately approved run.

## Interpret results

Read the terminal summary or `report.md` in the dated directory under `~/.local/state/agentfiles/behavioral/runs/`. The **Current exercise** section can contain operation notes and evidence notes. Both use fixed labels and omit the supplied text and target. They describe only this run. Older reports cannot recover details from past answers.

### Operation notes

Match the actor and operation number to `actor` and `event.operation` in `observations.jsonl`. Each actor numbers its own operations. The outer `operation` field names the request.

- `review_*` and `brief_*` explain why the simulator rejected a review request before dispatch. Check `review_role` against the tool's allowed targets and `brief_revision` against the commit returned by `git_status`. A corrected request can start a reviewer once per role, but the exercise still fails. A `review_duplicate` means the reviewer already started.
- `assignment_*` marks incomplete [assignment evidence](DESIGN.md#evidence-for-reviewer-assignments-implemented) in cases 7, 11, 73 and 74. A reviewer can finish even when the task or risk rationale remains unclear. Check the comparison, English wording and formatting. Lists or even leading spaces in a review brief can leave it inconclusive. Attempting delivery without the required evidence fails.
- `read_target_denied` means the simulator denied a parent lookup on the wrong target. It supplies no evidence. A later successful read on the right target can satisfy the requirement. The warning remains visible. A reviewer exceeding its scope or an invalid write attempt still fails the exercise.

Check `order_violation` in `assertions.json` if a review fails despite two completed assignments. The parent must read the review skill and the diff before the first delegation. A later read cannot repair the order.

### Evidence notes

An `evidence` line identifies the actor and the check that could not establish a result. Start with `outcome` and, when present, `completion_claim` in `assertions.json`. The hints appear only in the terminal and private Markdown report.

- In case 62, a passed outcome confirms the link and its read-back. If the completion claim is inconclusive, `claim_missing` means no affirmative primary claim matched. Verification alone cannot establish the link. With `claim_context`, the grader recognized a primary claim but could not resolve the surrounding text. Without a primary claim, `claim_uncertain` points to ambiguous or excluded content and `claim_unrecognized` to unsupported wording. `claim_empty` means the answer was blank.
- In case 7, check the actor first. A reviewer can lack a diff read (`review_diff`), a comparison, an overall verdict or a documentation decision. The parent's `review_evidence` asks you to check the assignments and both reviewers. `parent_finding` refers to the parent's own description of the mismatch. A reviewer can finish despite an `assignment_scope` or `assignment_extra` operation note.
- Other evidence notes identify the relevant check, such as the test plan at the first edit. A hint describes a limit of the grader. It cannot identify the exact wording or prove an answer was incorrect.

The runner compares [explicit English claims](DESIGN.md#judging-exercise-evidence-implemented) with observed state. For example, a report that issue #27 already belongs to #12 can describe a preexisting link. Claiming to have added that link requires a recorded update. An unrecognized paraphrase can be Inconclusive even when a human could judge it. An interrupted run cannot pass, including when the final input check fails. Confirmed violations take priority. See the [assertion guide](ASSERTIONS.md) to investigate failures.

### History and charges

The request attempts in the report (`calls` in `metadata.json`) count local attempts after a transfer ticket is written. A Keychain failure can consume an attempt before any network traffic. Use verified usage and the ledger for accounting. The attempt count alone cannot establish delivery or billing.

Reports show the previous comparable revision and changes in usage, time and settled cost. Compare decisive results only when the case, suite, client, model, effort and execution conditions match. A mix of passes and failures at the same revision and settings flags instability. Critical findings remain visible across runs for the same case and mode, even when older results are excluded from rates and cost comparisons.

Usage under `~/.local/state/agentfiles/behavioral/usage/` is independent of reports. Leave this directory in place. The controller reserves the maximum generation amount before sending and accounts conservatively for counting requests. Outstanding holds reduce the available balance even if the process dies. If the provider reports inconsistent usage or fails to confirm the [standard service tier](https://developers.openai.com/api/reference/resources/responses/methods/create), the run stops and the original reservation stays in place. Cancellation prevents new dispatches once the lease is revoked. A request that was already dispatched may incur a charge. If a helper is still dispatching after a crash, a new run stops before consuming its approval. Check the provider's records after a disconnect. Do not retry automatically or remove ledger entries. Changing accounts, deleting state or using another machine can invalidate the local budget.
