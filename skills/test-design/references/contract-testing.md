# Check a shared contract

Use these checks when clients, formats or interchangeable providers can drift. For a private calculation without a shared boundary, prefer a direct example. Locate the authoritative specification, schema or public interface and resolve conflicts before treating current behavior as expected.

## Build a shared suite

- Cover required fields, types, defaults, units and meaning. Specify observable effects, errors, ordering, timeouts, retry safety, cancellation and cleanup where promised.
- Run the same shared obligations against real providers and test doubles. Keep optional capabilities separate. Exercise representative clients against actual provider responses. Matching mocks alone leave conformance unverified.
- For independently released components, consider consumer-defined expectations verified by the provider. Confirm the expectations cover real use and still respect the public contract.

For example, if a stream promises exactly one terminal event, record events through shutdown for success, error and cancellation. Check ordering and late delivery. A fake that always completes synchronously may hide duplicate callbacks.

## Check compatibility in both directions

List supported old and new client/provider and reader/writer pairs. Use independently prepared fixtures. Exercise unsupported versions for safe rejection where required. Check downstream repositories, persisted data, doubles, documentation and migration needs before changing the contract.

Report versions and results by pairing, including unavailable providers. Shared guarantees leave provider-specific behavior and end-to-end integration to other checks.
