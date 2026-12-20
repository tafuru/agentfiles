# Protect the affected data flow

Trace the actor, input source, requested action, resource and destination. Identify where trust changes. Use established platform protections and isolated synthetic fixtures.

## Check access where the operation happens

- Validate input shape, size and resource limits before processing. Derive identity and ownership from trusted state. Check permission on the specific resource at the point of use, including background jobs and retries. Respect the project's rules for delegated access.
- Grant only the access needed. When authorization cannot be established, fail safely before reading protected content, writing data or sending a request on the user's behalf.
- Exercise an allowed operation and a denied one, using different owners' records when access depends on ownership. Check the response and side effects, including queued work. A disabled control or an error message alone cannot prove enforcement.

## Keep credentials out of diagnostics

Use the project's approved secret store. Limit where credentials travel and how long copies live. Keep secrets out of source, fixtures and reports. Select safe diagnostic fields before formatting messages. Check exception paths, nested causes, request URLs, traces and test artifacts as well as normal logs.

Induce a failure with a unique fake credential. Verify that useful failure details remain and the marker never appears in captured output. If a real secret appears, stop propagating it. Report the location without the value and follow the authorized incident process for containment and rotation.

For changes to where user data goes or how long it survives, also check [privacy](privacy.md).
