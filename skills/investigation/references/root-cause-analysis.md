# Root cause analysis

Use this for serious, recurring, or systemic failures, especially data loss, privacy incidents, or production disruption. If harm may be ongoing, flag the immediate risk and identify safe containment options. Respect authorization boundaries and preserve relevant evidence without copying sensitive payloads into the report.

1. Establish the impact, affected population, time window, and remaining uncertainty. Build a timeline from records with consistent timestamps.
2. Trace how the triggering event led to harm. Cite evidence for each link. Distinguish the mechanism that produced the failure from conditions that increased its likelihood, widened its impact, or delayed detection.
3. Ask which safeguard could have broken each link and why existing checks missed it. Keep unresolved links explicit.
4. Recommend prevention and detection measures. Give each a verification method and identify who can act on an alert.

## Example

A lost response triggered a retry. The server accepted both attempts as separate receipt jobs. Slow responses made retries frequent, and delivery success metrics hid duplicates. Recommend a stable receipt ID across retries and enforce uniqueness when queuing jobs. Verify that concurrent retries produce one delivery. Check for repeated deliveries with the same receipt ID and identify who handles the alert.
