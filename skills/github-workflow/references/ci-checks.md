# Interpret checks for the actual revision

Identify the PR head and base, required workflows and relevant runs. A PR run can test a synthetic merge commit. Establish which head and base it covers before relying on it. A run for an older revision cannot establish the current outcome. When using a [verification handoff](../../implementation/references/verification.md#pass-evidence-between-skills), match the job, inputs, configuration and environment as well as the revision.

For a [merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue), distinguish checks required before entry from checks on the temporary merge group. Verify that required workflows cover the group (`merge_group` for GitHub Actions, or the provider's queue trigger). Check results against the current group SHA, including after regrouping. Group results are expected only after entry. Report a missing required trigger as a blocker.

A status-only request ends with the observed result and known gaps. Follow up on causes only within the requested scope.

| Observation | Report and follow-up |
| --- | --- |
| Passed | State which relevant jobs and assertions ran. Check their actual scope. |
| Failed | Identify the first meaningful failure and compare it with the baseline. Distinguish code, test and infrastructure problems. |
| Pending, queued or running | Report incomplete verification and any known prerequisite. If asked to monitor, follow the same revision to a conclusion or an actual blocker. |
| No run | Check triggers, permissions, required approval, billing or runner availability. State only confirmed causes. |
| Skipped, neutral or cancelled | Report which evidence is missing even if the platform allows merging. |
| Passed on retry | Keep the original failure visible when unexplained. Record whether the revision or conditions changed. |

For local substitutes, state the command, environment, outcome and uncovered risks. Preserve the distinction between local evidence and the repository's required status. Never bypass a required check. Redact credentials and personal data from excerpts.

Inspect workflow triggers before predicting cost. [Draft creation and updates can start CI](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request). Marking ready alone may leave checks untouched. A conditionally skipped job and a filtered workflow can have [different effects on required status](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks). Do not rerun jobs, change workflows or spend more runner time merely to inspect status.
