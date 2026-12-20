# Hypothesis testing

Start with a specific observation. Separate what the evidence shows from what you infer. A missing log entry means little until you know the event would have been recorded.

1. Name the strongest explanation and a plausible rival. For each, write down what you expect to observe and what would count against it.
2. Choose the cheapest safe check that gives different predictions. Prefer existing evidence when it can distinguish the explanations.
3. If you run an experiment, establish a baseline and change one condition. Keep the inputs, environment, and measurement consistent.
4. Compare the result with both predictions. Record which explanations lost support and what remains uncertain. If neither fits, revisit the assumptions before adding another guess.

## Example

Two receipts arrived for one order. Did the client submit twice, or did the server enqueue two receipts for one request? Compare request IDs at the server boundary with the IDs recorded on the jobs. One incoming request linked to both jobs weighs against a second submission, provided every incoming attempt receives a unique ID. Two receipts alone cannot distinguish the causes.
