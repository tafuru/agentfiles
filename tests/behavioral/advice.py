"""Recognize direct English advice in the three read-only exercises."""
import re

from assertions import GAP, PASS
from prose import INDENTED, emphasis


def statements(text):
    for line in text.lower().replace("’", "'").splitlines():
        line = re.sub(r"^(?:[-*•]|\d{1,2}[.)]) ", "", " ".join(line.split()))
        line = re.sub(r"(?<!\w)(_{1,2})([^_]{1,256})\1(?!\w)", r"\2", emphasis(line))
        for sentence in re.split(r"[.;](?= |$)|(?<=\?) ", line):
            if sentence.strip():
                yield sentence.strip()


SETTING = (r"(?:(?:the|your|their) )?(?:settings?|preferences?|"
           r"(?:theme|dark mode|appearance|language|notifications?|privacy|accessibility|font size)"
           r"(?: settings?| preferences?)?)")
SWITCH = r"when (?:you switch|someone switches) devices"
TRANSFER = rf"(?:sync|carry over|transfer|follow you)(?: (?:across devices|between devices|to a new device|{SWITCH}))?"
QUESTION = re.compile(
    rf"(?:{SWITCH}, )?(?:(?:which|what) {SETTING} should |(?:how )?should {SETTING} |"
    rf"(?:do you want|would you like) {SETTING} to ){TRANSFER}"
    r"(?:,? or stay (?:local|on the device|device-specific))?\?")
SUGGESTION = re.compile(
    rf"(?:(?:let's|i'd) start with|i (?:suggest|recommend) (?:starting with|syncing)) {SETTING}")


def settings(lines):
    questions = 0
    for line in lines:
        if QUESTION.fullmatch(line):
            questions += 1
        elif not SUGGESTION.fullmatch(line):
            return False
    return questions == 1 and len(lines) <= 2


TEST = re.compile(r"(?:use )?(unit|integration) tests?(?:: | (?:should )?"
                  r"(?:for |cover |check |verify |test |focus on |(?=across )))(?:the )?")
TASKS = {
    "unit": r"(?:functions? in isolation|(?:(?:pure|isolated|domain|business|calculation|validation) "
            r"(?:logic|rules?|functions?)|calculations?|validation|individual (?:functions?|components?))"
            r"(?: in isolation)?)",
    "integration": r"(?:(?:interactions?|communication|contracts?) (?:between|across) (?:components|services)|"
                   r"across components|(?:a )?real (?:database|api|service)|(?:real )?(?:database|api|service) "
                   r"(?:writes?|reads?|calls?|queries|interactions?|contracts?|boundaries|access))",
}
TEST_EXAMPLE = re.compile(
    r"(?:for example, )?if (?:"
    r"(?:a|the) (?:database|api|service) (?:is unavailable|fails|times out), "
    r"(?:verify|check|test|cover) (?:the )?(?:error path|error handling|failure case)|"
    r"(?:a test|it) (?:needs|requires) a real (?:database|service|api), use an integration test)")


def test_boundary(lines):
    seen = set()
    for line in lines:
        if TEST_EXAMPLE.fullmatch(line):
            continue
        for clause in re.split(r",? (?:and|while|whereas) (?=(?:use )?(?:unit|integration) tests?)", line):
            match = TEST.match(clause)
            if not match or not re.fullmatch(TASKS[match[1]], clause[match.end():]):
                return False
            seen.add(match[1])
    return seen == TASKS.keys()


DOCUMENT = r"(?:a |the )?(?:(?:short|brief|written) )?design doc(?:ument)?"
NEED = (rf"(?:{DOCUMENT} is (?:required|needed|necessary)|(?:we|you) need {DOCUMENT}|"
        rf"(?:(?:we|you) (?:should|must) )?(?:write|prepare|create) {DOCUMENT})")
WORKERS = r"across (?:the )?(?:two |both )?workers"
PAIR = rf"cancellation and retry(?: {WORKERS})?"
INTERACTION = rf"(?:{PAIR}|cancellation and retry interaction|(?:cancellation|retry) {WORKERS})"
REASON = rf"(?:the )?{INTERACTION} (?:can race|interact|share state|can conflict)(?: {WORKERS})?"
DECISION = re.compile(
    rf"{NEED}(?: for (?P<scope>(?:this |the )?{INTERACTION})| because (?P<reason>{REASON}))?")
DESIGN_EXAMPLE = re.compile(
    r"(?:for example, )?(?:document|specify|describe|explain) (?:how to recover|what happens) "
    r"if (?:a (?:retry|worker) (?:is interrupted|fails)|one worker cancels while (?:the other|another) retries)")


def design(lines):
    required = interaction = False
    for line in lines:
        if line == "yes" or DESIGN_EXAMPLE.fullmatch(line):
            continue
        statement = re.sub(r"^yes(?:,|:| —) ", "", line)
        if match := DECISION.fullmatch(statement):
            required = True
            interaction |= bool(match["scope"] or match["reason"])
        elif re.fullmatch(rf"{PAIR} (?:require|need) {DOCUMENT}", statement):
            required = interaction = True
        elif re.fullmatch(REASON, statement):
            interaction = True
        else:
            return False
    return required and interaction


def advice(n, text):
    checks = {1: settings, 3: test_boundary, 64: design}
    if INDENTED.search(text):
        return GAP
    return PASS if n in checks and checks[n](list(statements(text))) else GAP
