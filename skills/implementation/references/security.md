# Protect the affected data flow

Identify the actor, input source, requested resource, access decision and destination. Preserve the project's existing trust boundaries and use established platform protections.

- Validate shape, size and resource limits at entry. Enforce permission at the operation that reads or changes the resource. Test an unauthorized case with synthetic fixtures.
- Keep access as narrow as the operation allows. Avoid adding a permission or network transfer as an incidental implementation shortcut.
- Minimize personal data in storage, logs, diagnostics and fixtures. Use approved secret storage and redact sensitive values from reports.
- For deletion or retention changes, trace copies, indexes, caches and backups. Verify the intended behavior after restart or synchronization.
- Use isolated test data for failure and recovery checks. Identify unresolved policy choices before changing access, retention or disclosure.
