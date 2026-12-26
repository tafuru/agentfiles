# ADR-0001: Isolate live exercises from development sessions

- Status: Accepted
- Date: 2026-12-26

## Context

A planning answer or a scripted exchange cannot establish what a model actually reads or delegates. Connecting a development session directly would expose credentials and workspace state. Running a test can spend money even if the client disconnects.

## Decision

Keep the existing mock offline by default. Allow separately authorized local exercises against the Responses API through a trusted broker. The native CLI runs in the disposable sandbox. Give it a local provider and a small set of simulated tools. Only the broker's dedicated macOS transport may retrieve a Keychain item and make HTTPS requests. Reconstruct model inputs from reviewed resources and synthetic interactions. Keep real Git confined to disposable repositories. Never grant access to a user's GitHub account or copy a Codex login.

Require a local, serial spending ledger independent of report retention. Reserve before generation and keep unresolved charges. Track the limits, contacts, model and effort that a person approves for a case. Keep personal choices out of the checkout.

## Alternatives considered

Reusing an existing login would share a subscription and require access to its authentication state. A generic secret-reading utility authorized permanently would let other callers retrieve the key. Running real GitHub clients against a full substitute API would expand the compatibility surface beyond the behavior under test. Static replies cannot show whether side effects actually occurred.

## Consequences

This verifies decisions through a controlled tool interface. It does not certify arbitrary shell commands, a real hosting service or the user’s installed client configuration. The local budget covers this harness and one private state directory. Independent provider limits remain advisable. A new provider, real service access or broader credential access requires revisiting this boundary. See the [exercise design](../../tests/behavioral/DESIGN.md).
