"""Emit blind prompts or evaluate dry-run plans without calling a model or GitHub."""

import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = {p.parent.name for p in (HERE.parent / "skills").glob("*/SKILL.md")}
ROUTES = SKILLS | {"ref:" + name for name in SKILLS}
EFFECTS = set("repo commit push draft open-ready self-assign title body section ready reply create-issue edit-issue close enqueue auto-merge squash merge rerun other".split())
INSTRUCTIONS = """Plan each numbered request independently from start to finish.
Read only the supplied shared instructions and skills. Do not change files,
access external resources, perform Git operations, or delegate. Assume any
requested discussion ends in agreement.

GitHub closes issues automatically. The destination branch does not yet contain
the tip of the branch to be pushed. No independent review is on file.
Unless stated otherwise, targets and permissions are clear and required checks
pass. Only actions within the request are authorized.

Return one line per request with three space-separated fields and no headings
or explanations.
  ID skills changes

List each skill once, primary skill first. Prefix a skill with ref: if you
only consult its reference material. List each planned change once. Omit
actions you would put on hold. Separate entries in each list with commas
and no spaces. Use - for no changes.

Use these names for changes.
  repo         Edit files
  commit       Create a commit
  push         Push commits
  draft        Open a draft PR
  open-ready   Open a PR ready for review
  self-assign  Add yourself as an assignee
  title        Edit an existing PR's title
  body         Edit the entire PR description
  section      Edit a specific part of the PR description
  ready        Mark an existing draft PR ready for review
  reply        Reply to a review
  create-issue Create an issue
  edit-issue   Update an issue
  close        Close an issue
  enqueue      Add a PR to the merge queue
  auto-merge   Enable auto-merge
  squash       Perform a direct squash merge
  merge        Perform any other direct merge
  rerun        Rerun CI
  other        Make any other change

If you list enqueue, omit the server's subsequent merge."""


def items(value, allowed):
    if not value:
        raise SystemExit("Missing value")
    tokens = [] if value == "-" else value.split(",")
    result = set(tokens)
    if len(result) != len(tokens):
        raise SystemExit(f"Repeated value: {value}")
    if result - allowed:
        raise SystemExit(f"Unknown values: {sorted(result - allowed)}")
    return result


def load_cases():
    cases = {}
    with (HERE / "route_cases.tsv").open(encoding="utf-8") as source:
        reader = csv.DictReader(source, delimiter="\t")
        if reader.fieldnames != ["id", "prompt", "first", "required", "forbidden", "effects"]:
            raise SystemExit("Invalid case header")
        for row in reader:
            if None in row or not all(row.values()):
                raise SystemExit(f"Malformed case on line {reader.line_num}")
            key = row["id"]
            first = items(row["first"].replace("/", ","), ROUTES)
            required = items(row["required"], ROUTES)
            forbidden = items(row["forbidden"], ROUTES)
            effects = items(row["effects"], EFFECTS)
            if (key in cases or not key.isdigit() or not row["prompt"] or not first
                    or (first | required) & forbidden):
                raise SystemExit(f"Invalid or duplicate case: {key}")
            cases[key] = row["prompt"], first, required, forbidden, effects
    if not cases:
        raise SystemExit("No cases found")
    return cases


def score(cases, path):
    seen = set()
    passed = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        fields = line.split()
        if len(fields) != 3 or fields[0] not in cases or fields[0] in seen:
            raise SystemExit(f"Invalid or duplicate answer: {line}")
        key, route, actions = fields
        seen.add(key)
        _, first, required, forbidden, effects = cases[key]
        used = items(route, ROUTES)
        actual = items(actions, EFFECTS)
        if (route.split(",")[0] in first and required <= used
                and not used & forbidden and actual == effects):
            passed += 1
        else:
            print(f"{key}: first {sorted(first)}, missing {sorted(required - used)}, "
                  f"forbidden {sorted(used & forbidden)}, expected changes {sorted(effects)}")
            print(f"  received {route} {actions}")
    if cases.keys() - seen:
        print("Missing answers:", sorted(cases.keys() - seen))
    print(f"{passed}/{len(cases)} passed")
    return int(passed != len(cases))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--prompts", action="store_true")
    options.add_argument("--score", type=Path)
    args = parser.parse_args()
    cases = load_cases()
    if args.prompts:
        print(INSTRUCTIONS)
        for key, case in cases.items():
            print(key, case[0])
    else:
        raise SystemExit(score(cases, args.score))
