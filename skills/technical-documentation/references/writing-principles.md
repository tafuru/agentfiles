# Technical writing principles

Start with the reader's task or decision. Identify what they already know, what they need to do next, and what could go wrong. Put the answer or outcome first. Include background where it changes a decision.

- Name the actor and the action. “The server rejects expired tokens” tells readers where the check happens.
- Put prerequisites and warnings before the affected step. Keep each condition close to the action it governs.
- Give readers an observable way to check the result. Replace “Verify that it worked” with the expected output, state, or behavior.
- Cut repeated context and filler. Keep exceptions, limits, and reasons that affect the reader's choices.
- Use the same terms and parallel phrasing for comparable actions. Choose a table when readers need to compare values across options.

Check claims against the relevant evidence. Separate observed behavior from intended behavior and flag unresolved uncertainty. Treat errors that change meaning or lead readers to take the wrong action as blocking. Leave stylistic preferences optional.

For additional examples, see [Google’s style highlights](https://developers.google.com/style/highlights) and [Microsoft’s writing tips](https://learn.microsoft.com/en-us/style-guide/top-10-tips-style-voice).
