"""Closed vocabulary for private exercise reports. Never include error text."""
from runner import Blocked


MAX_INPUT_TOKENS = 272_000
PHASES = ("count", "generate", "output", "run")
HINTS = {
    "keychain": "Check access to the selected Keychain item.",
    "credential_format": "Check the format of the stored API key.",
    "http_401": "Check the API key and project authorization.",
    "http_403": "Check project permissions for this operation.",
    "http_429": "Check provider rate limits and available quota.",
    "http_error": "Check provider availability and request compatibility.",
    "transport": "Check the connection and transport safeguards.",
    "oversized": "The reply exceeded the transport size limit.",
    "invalid_reply": "Check the response encoding and JSON structure.",
    "invalid_count": "Check the input count response and supported context length.",
    "incomplete": "Generation was incomplete. Check the output token limit.",
    "invalid_status": "The provider did not confirm completed generation.",
    "model_mismatch": "The reported model did not match the approved model.",
    "service_tier": "The provider did not confirm the standard service tier.",
    "missing_usage": "Check whether the provider returned a usage object.",
    "input_tokens": "Check the reported input tokens against the preflight count.",
    "output_tokens": "Check the reported output tokens against the approved limit.",
    "total_tokens": "Check whether the total matches the input and output counts.",
    "cache_reads": "Check the input details and cached token count.",
    "cache_writes": "Check the cache write count and remaining input tokens.",
    "cache_breakdown": "Check the cache write counts by lifetime.",
    "request_limit": "Check the remaining request allowance.",
    "token_limit": "Check the token allowance including maximum output.",
    "size_limit": "Check the request size limit.",
    "budget_limit": "Check the case and monthly balances including reservations.",
    "deadline": "Check the case deadline and approval expiry.",
    "cancelled": "The exercise was cancelled.",
    "ledger": "Check private ledger access and balances before another run.",
    "invalid_output": "Usage settled. Check the supported output and tool call formats.",
    "disclosure": "The safety check stopped output processing.",
    "interrupted": "Check the exercise prerequisites and isolation.",
}


def validate(record):
    if (not isinstance(record, dict) or record.get("phase") not in PHASES
            or type(record.get("reason")) is not str or record["reason"] not in HINTS):
        raise Blocked("Unknown diagnostic")
    if record.keys() == {"phase", "reason"}:
        return
    if (record.keys() != {"phase", "reason", "expected_input_tokens", "reported_input_tokens"}
            or record["phase"] != "generate" or record["reason"] != "input_tokens"):
        raise Blocked("Invalid diagnostic")
    expected, reported = record["expected_input_tokens"], record["reported_input_tokens"]
    if (not all(type(n) is int and 1 <= n <= MAX_INPUT_TOKENS for n in (expected, reported))
            or expected == reported):
        raise Blocked("Invalid input counts")


def diagnostic(phase, reason, *, input_counts=None):
    record = dict(phase=phase, reason=reason)
    if input_counts is not None:
        record["expected_input_tokens"], record["reported_input_tokens"] = input_counts
    validate(record)
    return record


def describe(record):
    validate(record)
    phase, reason = record["phase"], record["reason"]
    hint = HINTS[reason]
    if "expected_input_tokens" in record:
        hint = (f"Expected {record['expected_input_tokens']} input tokens, "
                f"reported {record['reported_input_tokens']}. Check the shared request settings.")
    return f"Stopped during {phase} · {reason} · {hint}"
