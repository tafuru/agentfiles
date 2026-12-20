#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
export HOME="$sandbox/home with spaces"
export CODEX_HOME="$sandbox/other codex"
skills="$HOME/.agents/skills"
mkdir -p "$skills" "$CODEX_HOME"
old_skill=create-architectural-decision-record
old_link="$skills/$old_skill"
old_source="$(pwd -P)/skills/$old_skill"
ln -s "$old_source" "$old_link"
./install.sh --check
[[ ! -e "$CODEX_HOME/AGENTS.md" && ! -L "$CODEX_HOME/AGENTS.md" && -L "$old_link" ]] || exit 1
echo local > "$skills/implementation"
if ./install.sh; then exit 1; fi
[[ $(cat "$skills/implementation") == local && ! -L "$CODEX_HOME/AGENTS.md" && -L "$old_link" ]] || exit 1
unlink "$skills/implementation"
ln -s "$sandbox/missing" "$skills/implementation"
if ./install.sh; then exit 1; fi
[[ -L "$skills/implementation" && ! -L "$CODEX_HOME/AGENTS.md" ]]
unlink "$skills/implementation"
echo local > "$CODEX_HOME/AGENTS.override.md"
if ./install.sh; then exit 1; fi
unlink "$CODEX_HOME/AGENTS.override.md"
# Local preferences belong to the user, including when CODEX_HOME is custom.
local_prefs="$CODEX_HOME/AGENTS.local.md"
printf '%s\n' 'private-language-marker' > "$local_prefs"
./install.sh
[[ ! -L "$old_link" && ! -e "$old_link" ]] || exit 1
./install.sh
cmp codex/AGENTS.md "$CODEX_HOME/AGENTS.md"
grep -Fq '${CODEX_HOME:-$HOME/.codex}/AGENTS.local.md' "$CODEX_HOME/AGENTS.md"
if grep -Eiq 'private-language-marker|Japanese' "$CODEX_HOME/AGENTS.md"; then exit 1; fi
[[ ! -L "$local_prefs" && $(cat "$local_prefs") == private-language-marker ]]
python3 tests/check_skill_links.py "$skills"
python3 tests/routing.py --prompts > /dev/null
for name in implementation requirements-discovery codebase-design code-review git-workflow github-workflow technical-documentation investigation; do
  [[ -L "$skills/$name" ]] || exit 1
  for file in skills/"$name"/agents/openai.yaml skills/"$name"/references/*.md; do
    cmp "$file" "$HOME/.agents/$file"
  done
done
for file in skills/*/SKILL.md skills/github-workflow/assets/{issue-change,issue-bug,issue-investigation,pull-request}.md; do
  cmp "$file" "$HOME/.agents/$file"
done
investigation="$skills/investigation"
for file in "$investigation"/references/{investigation-levels,hypothesis-testing,debugging,root-cause-analysis}.md \
            "$investigation"/references/{external-research,source-evaluation,literature-review}.md \
            "$investigation"/references/{benchmarking,statistical-analysis,evidence-and-confidence,reporting}.md; do
  [[ -s "$file" ]] || { echo "Missing investigation resource  $file" >&2; exit 1; }
done
docs="$skills/technical-documentation"
for file in "$docs"/references/{documentation-strategy,writing-principles,english-style,terminology}.md \
            "$docs"/references/{project-documentation,specifications,architecture-and-design,decision-records}.md \
            "$docs"/references/{user-documentation,documentation-review,maintenance,research-reports}.md \
            "$docs"/assets/{readme,specification,architecture,design,adr,research-report}.md; do
  [[ -s "$file" ]] || { echo "Missing documentation resource  $file" >&2; exit 1; }
done
for obsolete in tdd grilling git-commit "$old_skill"; do
  [[ ! -e "$skills/$obsolete" && ! -L "$skills/$obsolete" ]] || exit 1
done
unlink "$skills/implementation"
echo local > "$skills/implementation"
ln -s "$old_source" "$old_link"
./install.sh --uninstall
[[ ! -L "$old_link" && ! -e "$old_link" ]] || exit 1
[[ ! -L "$CODEX_HOME/AGENTS.md" && ! -L "$skills/code-review" && ! -L "$skills/github-workflow" && ! -L "$docs" && ! -L "$investigation" && $(cat "$skills/implementation") == local ]]
[[ ! -L "$local_prefs" && $(cat "$local_prefs") == private-language-marker ]]
unset CODEX_HOME
unlink "$skills/implementation"
ln -s "$sandbox/another checkout/skills/$old_skill" "$old_link"
./install.sh
cmp codex/AGENTS.md "$HOME/.codex/AGENTS.md"
[[ ! -e "$HOME/.codex/AGENTS.local.md" && ! -L "$HOME/.codex/AGENTS.local.md" ]]
./install.sh --uninstall
[[ -L "$old_link" && $(readlink "$old_link") == "$sandbox/another checkout/skills/$old_skill" ]] || exit 1
unlink "$old_link"
echo local > "$old_link"
./install.sh
./install.sh --uninstall
[[ ! -L "$old_link" && $(cat "$old_link") == local ]] || exit 1
./install.sh --uninstall
[[ ! -L "$HOME/.codex/AGENTS.md" ]]
echo "OK"
