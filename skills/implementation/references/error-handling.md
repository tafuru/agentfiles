# Preserve state through failure

Trace what has already happened when an operation fails. Identify the last safe point and which layer can recover or tell the user what to do.

- Distinguish absent data, invalid data, temporary unavailability, cancellation and unexpected failures. Preserve diagnostic context without exposing sensitive values.
- Use a fallback only when it preserves the intended contract. Treating an unreadable file as empty can cause the next save to destroy valid data.
- Validate before committing changes. Prefer atomic replacement or a documented recovery path. Release resources on all exits.
- Retry only transient failures when repeating the operation is safe. Bound attempts, respect cancellation and check whether a previous attempt already succeeded.
- Test a failure after a partial effect. Check what the caller observes, what remains durable and what a second attempt does.
