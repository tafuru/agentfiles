# Match the effort to the decision

Assess the consequence of a wrong answer, the uncertainty that remains and the cost of obtaining better evidence. Scale each open question separately.

| Depth | When useful | Evidence to seek |
| --- | --- | --- |
| 1 · Direct | A narrow, low-risk fact | Check the relevant code, configuration or primary documentation for the exact version. A decisive source can suffice. |
| 2 · Standard | An unclear cause or ordinary trade-off | Compare plausible explanations or options under the same constraints. Check logs, primary sources or a targeted reproduction. |
| 3 · Detailed | A consequential commitment, serious incident or conflicting evidence with significant impact | Broaden the search, test counterexamples, compare representative workloads and assess long-term effects. Add an independent assessment when it could resolve uncertainty. |

Escalate when the original explanation fails or wider effects emerge. A task can include a simple lookup and a consequential decision. Spend effort where it could alter the latter.

Start with available evidence and a cheap pilot. Prefer local work when representative. Respect time, data and cost limits. Do not start unapproved paid jobs or rerun hosted CI just to inspect status.

Stop when the evidence answers the question, another check is unlikely to affect the decision, or further work is blocked or disproportionate. Try useful alternatives within scope first. If the remaining uncertainty matters, state what prevents resolution and what would change the recommendation.
