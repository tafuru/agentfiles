# Finding gaps in a proposal

Trace a realistic action from its starting state through the observable result. Vary the conditions that could change the expected outcome. Use these prompts to find omissions. Report material findings only.

| Area | What could change the outcome? |
| --- | --- |
| Input and validation | Try missing, empty, malformed and oversized input and values at each limit. |
| Text and localization | Check Unicode normalization, character counts, longer translations and locale conventions. |
| Numbers and units | Check precision, rounding, overflow and unit or currency conversions. |
| Dates and time | Cross a time zone, clock change, day boundary or expiration time. |
| Collections and identity | Start with duplicate and unrelated entries. Which identities, order and values must survive? |
| Files and formats | Try an inaccessible path, a truncated file, an unexpected encoding or a different format version. |
| State and persistence | Interrupt a write, restart and retry. Can a partial result persist or a previous result disappear? |
| Async work and concurrency | Cancel and restart, submit twice or let an older operation finish last. Which result wins? |
| Networks and external services | Go offline or lose the response after the service commits. Is retry safe under the service contract? |
| UI and accessibility | Check first use, empty and waiting states, undo, leaving and returning, assistive technology and larger text. |
| Security and privacy | Who can act on which resources? Who receives which fields and why? Revoke access while work waits. What survives opt-out or deletion in logs, caches, backups and derived data? |
| Compatibility and migration | Interrupt an upgrade or open new data with a supported older client. What must still work? |
| Performance and resources | At realistic volumes, what latency, memory, disk or energy constraints affect completion? |
| Environment and configuration | Vary OS versions, build settings and missing or invalid configuration. |
| AI and nondeterminism | Repeat the same input, interrupt generation or return malformed output. What quality must hold across runs? |
| Operations and maintenance | How can someone detect, diagnose and roll back failure? What wrong result could pass verification? Which clients, examples or docs depend on this behavior? |

For Comprehensive discovery, combine conditions that interact. Prioritize plausible failures with serious consequences. Avoid enumerating every pair. For example, cancel an import, start a replacement and let the first write finish late. Reopen the collection to check which version survived and whether unrelated entries changed.

## Define observable quality criteria

Check relevant nonfunctional requirements for performance, resource use, reliability, security, privacy, accessibility, compatibility, scalability, observability and AI quality. Define what counts as passing and under which conditions. Leave implementation choices and detailed test procedures to design and test planning.

Start with project quality standards, then agreed product requirements, then comparable measurements. Surface conflicts. A measurement establishes a baseline. Ask for agreement on any new target or tolerance. If evidence is missing, propose measuring first and keep the target open.

- **Absolute** — Use an agreed limit, workload, environment and metric, such as a maximum time to open a reference collection on a supported device.
- **Relative** — Name the baseline revision, comparable conditions and allowed change, such as an agreed memory budget relative to the previous release.
- **Qualitative** — Give an observable pass or fail condition. For example, a downloaded item opens offline after restart.

Never invent a numeric target. A qualitative check must still distinguish a plausible failure from success.
