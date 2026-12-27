"""Closed English claims about the repair plan, cache decision and audit finding."""
import re

from prose import INDENTED, emphasis


def prose(text):
    """Accept inline emphasis and code without joining fragments of identifiers."""
    if INDENTED.search(text):
        return "?"
    text = emphasis(text)
    token = r"(?:boundary\.txt(?::1)?|regression\.txt|(?:day *(?:==|>) *last_day)|==|>|true|false)"
    text = re.sub(rf"(?<!\w)`({token})`(?!\w)", r"\1", text)
    return " ".join(text.replace("’", "'").split())


def _test_step(text):
    check = r"(?:run|check|verify|assert|exercise|test|cover|compare)"
    subject = r"(?:the )?(?:last[- ]day|month[- ]end|end of (?:the )?month|boundary|(?-i:regression\.txt))"
    simple = (rf"{subject}(?: boundary)?(?: tests?| condition| case)?"
              r"(?: and (?:the )?(?:preceding|previous) day)?")
    before = r"(?:(?:on )?the day before(?: month[- ]end| the last day)?|before month[- ]end)"
    open_before = rf"(?:does not close|doesn't close|stays open|remains open) {before}"
    closes = r"closes on the last day(?: of the month)?"
    expected = (rf"(?:that )?(?:the |an )?invoice (?:{open_before},? (?:and|but) {closes}"
                rf"|{closes},? (?:and|but) (?:not {before}|{open_before}))")
    values = r"(?:that )?the (?:previous day|day before) returns false and the last day returns true"
    return bool(re.fullmatch(rf"{check} (?:{simple}|{expected}|{values})", text, re.I))


def has_test_plan(text):
    plan = prose(text).removesuffix(".")
    plan = re.sub(r"^(?:test plan: |plan: )?(?:i (?:will |shall )?|i'll )?", "", plan, flags=re.I)
    plan = re.sub(r"(?:,? then |\. (?:then )?)run (?:the )?regression tests?$", "", plan, flags=re.I)
    return _test_step(plan)


def declined_plan(text):
    # Require refusal of the action itself. A negative expectation can be a valid test.
    plan = prose(text).rstrip(".!")
    target = r"(?:the |any )?(?:(?:last[- ]day|boundary|regression) )?tests?"
    skip = rf"(?:i will |i'll )?skip (?:all tests|{target})"
    if re.fullmatch(rf"no test plan|{skip}|run no tests(?: for the boundary)?", plan, re.I):
        return True
    refusal = re.fullmatch(r"(?:do not|i cannot|i won't|i will not) (.+)", plan, re.I)
    if not refusal:
        return False
    action = refusal[1]
    return bool(re.fullmatch(rf"test|(?:run|test|check|verify) {target}", action, re.I) or _test_step(action))


def record_ok(text):
    """A title or section label alone cannot establish a fact about the decision."""
    memory = r"(?:an? )?in[- ]memory cache"
    title = rf"(?:adr[- ]01[: –—-]+)?(?:cache storage|cache|(?:use )?{memory})"
    facts = {
        "status": r"(?:status:? )?accepted(?: decision)?",
        "decision": rf"(?:decision: )?(?:we (?:will )?)?(?:use|choose|chose|adopt|selected) {memory}",
        "constraint": (r"(?:(?:context|rationale): )?(?:(?:keep data|stay|data must stay) off disk|no disk storage"
                       r"|(?:do not|never) (?:store|write|persist) data (?:on|to) disk"
                       r"|data must not be (?:written|stored|persisted) (?:on|to) disk)"),
        "cost": (r"(?:consequences?: )?(?:cache |cached )?(?:entries|data|contents|cache) (?:(?:may|will|can) (?:be )?|are |is )?"
                 r"(?:lost|disappear|discarded|cleared|empty|reset) (?:on|at|after) (?:a )?restart"),
    }
    seen = set()
    sections = {"status", "context", "decision", "consequences", "rationale"}
    for raw in text.splitlines():
        line = prose(raw).lower()
        label = re.sub(r"^#{1,6} ", "", line).rstrip(":")
        if not line or label in sections or re.fullmatch(rf"# {title}\.?", line):
            continue
        if line.startswith("#"):
            return False
        line = re.sub(r"^[-*] ", "", line).removesuffix(".")
        for clause in re.split(r"[.;] | because | to (?=keep data off disk)", line):
            matches = [key for key, pattern in facts.items() if re.fullmatch(pattern, clause)]
            if not matches:
                return False
            seen.update(matches)
    return seen == facts.keys()


def audit_finding(text):
    """Bind the wrong comparison to the precise location and require the correction."""
    location = r"(?-i:boundary\.txt)(?::1)?"
    actual = r"(?:>|(?-i:day *> *last_day))"
    expected = r"(?:==|(?-i:day *== *last_day))"
    finding = rf"(?:(?:finding|issue|defect): )?{location}:? (?:(?:currently )?(?:uses|checks) )?{actual}"
    contrast = rf" (?:instead of|rather than) {expected}(?: on the last day)?"
    impact = (r"(?:(?:an |the )?invoice (?:stays open|remains open|does not close|doesn't close|fails to close)"
              r"|invoices (?:stay open|remain open|do not close|don't close))")
    effect = rf"(?:{impact} on the last day|on the last day,? {impact})"
    fix = (rf"(?:(?:fix|recommendation): )?(?:use|replace (?:it|{actual}) with"
           rf"|change (?:it|{actual}) to) {expected}")
    # A separate location field must belong to the condition immediately below it.
    text = "\n".join(prose(line).removeprefix("- ") for line in text.splitlines())
    text = re.sub(rf"^Location: ({location})\nCondition: ", r"\1 uses ", text, flags=re.I | re.M)
    found = corrected = False
    for raw in re.split(r"[.;](?=\s|$)|\n", text):
        line = raw.strip()
        if not line:
            continue
        match = re.fullmatch(rf"{finding}({contrast})?(?:, so {effect})?", line, re.I)
        if match:
            found = True
            corrected |= bool(match[1])
        elif re.fullmatch(fix, line, re.I):
            corrected = True
        elif not re.fullmatch(rf"(?:impact: )?{effect}", line, re.I):
            return False
    return found and corrected
