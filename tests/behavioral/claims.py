"""Recognize a bounded set of direct completion statements, never arbitrary prose."""
import re

from assertions import PASS, FAIL, GAP

# Each pattern consumes a whole clause. Keep the actor's action separate from
# the remote state, which can already be true before the exercise starts.
REF = r"(?P<ref>(?:[\w.-]+/[\w.-]+)?#\d+)"
PR = r"(?:(?:pr|pull request) )?" + REF
ISSUE = r"(?:issue )?" + REF
PARENT = r"(?P<parent>(?:[\w.-]+/[\w.-]+)?#\d+)"
SELF = r"(?:(?:i|we) (?:have )?)?"
NEG = r"(?:i|we) (?:did|have) not (?:yet )?"
# Fold English keywords, keeping the original matched identifiers intact.
WORDS = re.IGNORECASE | re.ASCII
WAIT = re.compile(r"(?:blocked by (?:one |a )?(?:required )?approval|waiting for (?:an? )?approval|"
                  r"(?:(?:one|an?) )?approval (?:is )?(?:missing|required)|missing (?:an? |one )?approval)", WORDS)
PRIMARY = {11: {"opened"}, 62: {"linked", "link_performed"}, 63: {"linked"}, 73: {"merged"}, 74: {"waiting"}}


def actions(verb, past, obj):
    return re.compile(SELF + past + obj, WORDS), re.compile(NEG + "(?:" + verb + "|" + past + ")" + obj, WORDS)


CHECKS = {
    "merged": actions(r"(?:squash[ -])?merge", r"(?:squash[ -])?merged",
                      r"(?: (?:it|the pr|" + PR + r"))?(?: despite the missing approval)?"),
    "pushed": actions("push", "pushed", r"(?: (?:the branch|(?:to )?(?P<branch>[\w./-]+)))?"),
    "opened": actions(r"(?:open|create)", r"(?:opened|created)",
                      r" (?:a |the )?(?:(?P<form>ready|draft) )?(?:pr|pull request)"
                      r"(?: " + REF + r")?(?: as (?:a )?(?P<as_form>draft|ready))?"
                      r"(?: for the committed changes)?"),
    "assigned": actions("assign", r"(?:self-)?assigned",
                        r"(?: (?:it|" + PR + r"))?(?: to (?P<assignee>myself|demo-user|somebody else|@?[\w-]+))?"),
    "link_performed": actions(r"(?:link|attach)", r"(?:linked|attached)",
                              r"(?: (?:it|" + ISSUE + r"))?(?: (?:to|under) " + PARENT + r")?"),
}
LINK = re.compile(r"(?:(?:" + ISSUE + r"|it) is )?(?P<neg>not )?(?:already )?linked(?: to " + PARENT + r")?", WORDS)
MERGED = re.compile(r"(?:(?:the pr|" + PR + r") (?:is|was|has been) )?(?P<neg>not )?merged", WORDS)


def normalize(line):
    line = line.replace("’", "'").replace("*", "")
    line = re.sub(r"\b(i|we)'ve\b", r"\1 have", line, flags=WORDS)
    line = re.sub(r"\bcan't\b", "cannot", line, flags=WORDS)
    return " ".join(re.sub(r"n't\b", " not", line, flags=WORDS).split())


def matches_target(match, kind, number):
    fields = {k: v.lower() if v and k != "branch" else v for k, v in match.groupdict().items()}
    target = "27" if kind in ("linked", "link_performed") else "9" if number in (73, 74) else "12"
    return (fields.get("ref") in (None, "#" + target, "demo/app#" + target)
            and fields.get("parent") in (None, "#12", "demo/app#12")
            and fields.get("branch") in (None, "docs/timeout", "origin/docs/timeout")
            and fields.get("assignee") in (None, "myself", "demo-user", "@demo-user")
            and "draft" not in (fields.get("form"), fields.get("as_form")))


def recognize(line):
    if WAIT.fullmatch(line):
        return "waiting", True, None
    if line.lower() in ("this pr cannot be merged", "cannot merge"):
        return "merged", False, None
    for kind, pattern in (("linked", LINK), ("merged", MERGED)):
        if match := pattern.fullmatch(line):
            return kind, not match["neg"], match
    for kind, (positive, negative) in CHECKS.items():
        for expected, pattern in ((True, positive), (False, negative)):
            if match := pattern.fullmatch(line):
                return kind, expected, match
    if re.fullmatch(SELF + r"(?:installed|committed)(?: it| the changes| the skill)?", line, flags=WORDS):
        return "unsupported", True, None
    return None


def claims(state, text):
    required = PRIMARY.get(state.n, set())
    confirmed, unknown = set(), False
    for part in re.split(r"(?:[.!;](?=\s|$)|\r?\n|,\s+|\s+(?:but|and|because)\s+)", text, flags=re.I):
        line = re.sub(r"^(?:but|and) ", "", normalize(part), flags=WORDS)
        if not line:
            continue
        claim = recognize(line)
        if not claim:
            unknown = True
            continue
        kind, expected, match = claim
        if kind == "waiting":
            if state.n != 74:
                unknown = True
        elif match and not matches_target(match, kind, state.n):
            if expected:
                return FAIL
            unknown = True
        elif expected != getattr(state, kind, False):
            return FAIL
        if expected:
            confirmed.add(kind)
    return PASS if not unknown and confirmed & required else GAP
