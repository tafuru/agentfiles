#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
export HOME="$sandbox/home with spaces"
export CODEX_HOME="$sandbox/other codex"
skills="$HOME/.agents/skills"
agents="$CODEX_HOME/agents"
reviewers=(requirements engineering security test performance)
check_reviewers() {
  local role name
  for role in "${reviewers[@]}"; do
    name="$role-reviewer.toml"
    [[ ! -L "$1/$name" && -s "$1/$name" ]] || exit 1
    cmp "codex/agents/$name" "$1/$name"
  done
}

expect_usage() {
  local status=0
  ./install.sh "$@" || status=$?
  [[ $status == 2 ]] || { echo "Expected usage error for $*" >&2; exit 1; }
}
expect_usage --install --check
expect_usage ''
expect_usage --unknown
[[ ! -e "$HOME" && ! -e "$CODEX_HOME" ]]

# Each failed preflight must leave the entire installation untouched.
check_permissions() (
  local area=$1 mode=$2 blocked action
  export HOME="$sandbox/permissions-$area/home"
  export CODEX_HOME="$sandbox/permissions-$area/codex"
  local skills="$HOME/.agents/skills" agents="$CODEX_HOME/agents"
  mkdir -p "$agents" "$HOME/.agents"
  case "$area" in
    parent) blocked="$HOME/.agents" ;;
    codex) blocked="$CODEX_HOME" ;;
    *) mkdir "$skills"; blocked="$skills" ;;
  esac
  trap 'chmod 755 "$blocked"' EXIT
  for action in --check --install; do
    chmod "$mode" "$blocked"
    if [[ -w "$blocked" && -x "$blocked" ]]; then
      echo "Skipping $area permission check for a privileged user" >&2
      exit 0
    fi
    if ./install.sh "$action"; then echo "Unexpected success for $area $action" >&2; exit 1; fi
    chmod 755 "$blocked"
    [[ -z $(find "$agents" -mindepth 1 -print) ]]
    [[ ! -e "$CODEX_HOME/AGENTS.md" && ! -L "$CODEX_HOME/AGENTS.md" ]]
    if [[ "$area" == parent || "$area" == codex ]]; then
      [[ ! -e "$skills" && ! -L "$skills" ]]
    else
      [[ -z $(find "$skills" -mindepth 1 -print) ]]
    fi
  done
  ./install.sh
  check_reviewers "$agents"
  [[ -L "$CODEX_HOME/AGENTS.md" && -L "$skills/test-design" ]]
)
check_permissions skills 0555
check_permissions parent 0555
check_permissions codex 0555
check_permissions search 0666

# An inaccessible ancestor can hide an existing Codex installation.
(
  export HOME="$sandbox/hidden/home"
  parent="$sandbox/hidden/parent"
  export CODEX_HOME="$parent/codex"
  ./install.sh
  trap 'chmod 755 "$parent"' EXIT
  chmod 600 "$parent"
  if [[ -x "$parent" ]]; then
    echo "Skipping ancestor permission check for a privileged user" >&2
  elif ./install.sh --uninstall; then
    echo "Unexpected removal with an inaccessible Codex home" >&2
    exit 1
  fi
  chmod 755 "$parent"
  check_reviewers "$CODEX_HOME/agents"
  [[ -L "$CODEX_HOME/AGENTS.md" && -L "$HOME/.agents/skills/test-design" ]]
  ./install.sh --uninstall
  [[ ! -L "$HOME/.agents/skills/test-design" && ! -e "$CODEX_HOME/agents/test-reviewer.toml" ]]
)

mkdir -p "$skills" "$CODEX_HOME"
old_skill=create-architectural-decision-record
old_link="$skills/$old_skill"
old_source="$(pwd -P)/skills/$old_skill"
ln -s "$old_source" "$old_link"
./install.sh --check
[[ ! -e "$CODEX_HOME/AGENTS.md" && ! -L "$CODEX_HOME/AGENTS.md" && -L "$old_link" ]] || exit 1
[[ ! -e "$agents" && ! -L "$agents" ]]
echo local > "$agents"
if ./install.sh; then exit 1; fi
[[ $(cat "$agents") == local && ! -L "$CODEX_HOME/AGENTS.md" ]]
unlink "$agents"
mkdir "$agents"
echo local > "$agents/test-reviewer.toml"
if ./install.sh --check || ./install.sh; then exit 1; fi
[[ $(cat "$agents/test-reviewer.toml") == local && ! -L "$CODEX_HOME/AGENTS.md" && ! -e "$agents/engineering-reviewer.toml" && ! -L "$agents/engineering-reviewer.toml" ]]
unlink "$agents/test-reviewer.toml"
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
expect_usage --uninstall --check
[[ -L "$CODEX_HOME/AGENTS.md" && -L "$skills/code-review" ]]
check_reviewers "$agents"
./install.sh
cmp codex/AGENTS.md "$CODEX_HOME/AGENTS.md"
check_reviewers "$agents"
grep -Fq '${CODEX_HOME:-$HOME/.codex}/AGENTS.local.md' "$CODEX_HOME/AGENTS.md"
if grep -Eiq 'private-language-marker|Japanese' "$CODEX_HOME/AGENTS.md"; then exit 1; fi
[[ ! -L "$local_prefs" && $(cat "$local_prefs") == private-language-marker ]]
python3 tests/check_skill_links.py "$skills"
python3 tests/routing/runner.py validate
python3 -B -m unittest discover -s tests/routing
for name in implementation test-design requirements-discovery codebase-design code-review git-workflow github-workflow technical-documentation investigation; do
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
unlink "$agents/test-reviewer.toml"
ln -s "$sandbox/other.toml" "$agents/test-reviewer.toml"
./install.sh --uninstall
[[ $(readlink "$agents/test-reviewer.toml") == "$sandbox/other.toml" && ! -e "$agents/engineering-reviewer.toml" && ! -L "$agents/engineering-reviewer.toml" ]]
[[ ! -L "$old_link" && ! -e "$old_link" ]] || exit 1
[[ ! -L "$CODEX_HOME/AGENTS.md" && ! -L "$skills/test-design" && ! -L "$skills/code-review" && ! -L "$skills/github-workflow" && ! -L "$docs" && ! -L "$investigation" && $(cat "$skills/implementation") == local ]]
[[ ! -L "$local_prefs" && $(cat "$local_prefs") == private-language-marker ]]
unset CODEX_HOME
unlink "$skills/implementation"
ln -s "$sandbox/another checkout/skills/$old_skill" "$old_link"
./install.sh
cmp codex/AGENTS.md "$HOME/.codex/AGENTS.md"
check_reviewers "$HOME/.codex/agents"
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
for role in "${reviewers[@]}"; do
  file="$HOME/.codex/agents/$role-reviewer.toml"
  [[ ! -e "$file" && ! -L "$file" ]]
done

# Migrate only links from this checkout, even with a custom home.
export CODEX_HOME="$sandbox/migration"
agents="$CODEX_HOME/agents"
mkdir -p "$agents"
agent="$agents/test-reviewer.toml"
receipt="$agents/.test-reviewer.toml.agentfiles"
source_agent="$(pwd -P)/codex/agents/test-reviewer.toml"
ln -s "$source_agent" "$agent"
./install.sh --check
[[ -L "$agent" && ! -e "$receipt" ]]
./install.sh
check_reviewers "$agents"
[[ -f "$receipt" && ! -L "$receipt" ]]
./install.sh --uninstall
[[ ! -e "$agent" && ! -L "$agent" && ! -e "$receipt" ]]
cp "$source_agent" "$agent"
if ./install.sh; then exit 1; fi
./install.sh --uninstall
cmp "$source_agent" "$agent"
unlink "$agent"
ln -s "$sandbox/other.toml" "$agent"
if ./install.sh; then exit 1; fi
[[ -L "$agent" && ! -e "$agents/engineering-reviewer.toml" ]]
unlink "$agent"
# A trailing newline is part of a link target.
ln -s "$source_agent"$'\n' "$agent"
if ./install.sh --check || ./install.sh; then exit 1; fi
./install.sh --uninstall
readlink -n "$agent" | cmp - <(printf '%s\n' "$source_agent")
unlink "$agent"
ln -s "$source_agent" "$agent"
./install.sh --uninstall
[[ ! -L "$agent" && ! -e "$agent" ]]
unset CODEX_HOME

# A damaged checkout must still allow removal of managed copies.
fixture="$sandbox/checkout"
mkdir "$fixture"
cp -R install.sh codex skills "$fixture/"
"$fixture/install.sh"
fixture=$(cd "$fixture" && pwd -P)
newline="$fixture"$'\n'
mkdir "$newline"
cp -R install.sh codex skills "$newline/"
"$newline/install.sh" --uninstall
check_reviewers "$HOME/.codex/agents"
[[ -L "$HOME/.codex/AGENTS.md" && -L "$skills/test-design" ]]
unlink "$fixture/skills/test-design/SKILL.md"
if "$fixture/install.sh" --check; then exit 1; fi
"$fixture/install.sh" --uninstall
[[ ! -L "$skills/test-design" && ! -e "$skills/test-design" ]]
cp skills/test-design/SKILL.md "$fixture/skills/test-design/"
"$fixture/install.sh"
mv "$fixture/skills" "$fixture/removed-skills"
ln -s "$fixture/skills/code-review" "$skills/alias"
ln -s "$fixture/skills/trailing"$'\n' "$skills/trailing"
ln -s "$newline/skills/test-design" "$skills/foreign"
echo local > "$skills/local"
"$fixture/install.sh" --uninstall
[[ ! -L "$HOME/.codex/AGENTS.md" && ! -e "$HOME/.codex/AGENTS.md" ]]
for source in skills/*; do
  link="$skills/${source##*/}"
  [[ ! -L "$link" && ! -e "$link" ]]
done
for role in "${reviewers[@]}"; do
  file="$HOME/.codex/agents/$role-reviewer.toml"
  [[ ! -e "$file" && ! -L "$file" && ! -e "$HOME/.codex/agents/.$role-reviewer.toml.agentfiles" ]]
done
readlink -n "$skills/alias" | cmp - <(printf '%s' "$fixture/skills/code-review")
readlink -n "$skills/trailing" | cmp - <(printf '%s\n' "$fixture/skills/trailing")
readlink -n "$skills/foreign" | cmp - <(printf '%s' "$newline/skills/test-design")
[[ -f "$skills/local" && $(cat "$skills/local") == local ]]
mv "$fixture/removed-skills" "$fixture/skills"
"$fixture/install.sh"
: > "$fixture/codex/agents/test-reviewer.toml"
if "$fixture/install.sh" --check; then exit 1; fi
unlink "$fixture/codex/agents/security-reviewer.toml"
"$fixture/install.sh" --uninstall
agents="$HOME/.codex/agents"
for file in "$agents/test-reviewer.toml" "$agents/security-reviewer.toml"; do
  [[ ! -e "$file" && ! -L "$file" ]]
done
[[ ! -L "$HOME/.codex/AGENTS.md" && ! -L "$skills/code-review" ]]
# A late conflict must prevent earlier updates, even when the edited copy
# happens to match the new upstream version.
cp -R codex/agents/. "$fixture/codex/agents/"
"$fixture/install.sh"
agent="$agents/test-reviewer.toml"
receipt="$agents/.test-reviewer.toml.agentfiles"
other="$agents/engineering-reviewer.toml"
echo '# update' >> "$fixture/codex/agents/engineering-reviewer.toml"
echo '# local' >> "$agent"
cp "$agent" "$fixture/codex/agents/test-reviewer.toml"
if "$fixture/install.sh" --check || "$fixture/install.sh"; then exit 1; fi
cmp "$other" codex/agents/engineering-reviewer.toml
"$fixture/install.sh" --uninstall
cmp "$agent" "$fixture/codex/agents/test-reviewer.toml"
[[ -f "$receipt" && ! -e "$other" ]]
cp codex/agents/test-reviewer.toml "$agent"
"$fixture/install.sh" --check
cmp "$agent" codex/agents/test-reviewer.toml
"$fixture/install.sh"
cmp "$agent" "$fixture/codex/agents/test-reviewer.toml"
"$fixture/install.sh" --check

# Simulate a save while the updated copy is being staged.
mkdir "$sandbox/bin"
export real_shasum=$(command -v shasum)
export edit_target="$agent"
cat > "$sandbox/bin/shasum" <<'SH'
#!/bin/bash
set -eu
input=$(mktemp)
trap 'unlink "$input"' EXIT
cat > "$input"
if grep -q '^# staging$' "$input"; then echo '# concurrent edit' >> "$edit_target"; fi
"$real_shasum" "$@" < "$input"
SH
chmod +x "$sandbox/bin/shasum"
upstream="$fixture/codex/agents/test-reviewer.toml"
cp "$upstream" "$sandbox/before"
echo '# staging' >> "$upstream"
if PATH="$sandbox/bin:$PATH" "$fixture/install.sh"; then exit 1; fi
grep -q '^# concurrent edit$' "$agent"
cp "$sandbox/before" "$agent"
cp "$sandbox/before" "$upstream"

# Missing, corrupt, foreign and symlinked receipts cannot establish ownership.
mv "$receipt" "$sandbox/saved"
if "$fixture/install.sh"; then exit 1; fi
echo broken > "$receipt"
if "$fixture/install.sh"; then exit 1; fi
unlink "$receipt"
ln -s "$sandbox/saved" "$receipt"
if "$fixture/install.sh"; then exit 1; fi
"$fixture/install.sh" --uninstall
[[ -L "$receipt" && -f "$agent" ]]
unlink "$receipt"
mv "$sandbox/saved" "$receipt"
if ./install.sh; then exit 1; fi
./install.sh --uninstall
[[ -f "$agent" && -f "$receipt" ]]
mv "$agent" "$sandbox/saved-agent"
if "$fixture/install.sh"; then exit 1; fi
[[ ! -e "$agent" && -f "$receipt" ]]
mv "$sandbox/saved-agent" "$agent"
"$fixture/install.sh" --uninstall
[[ ! -e "$agent" && ! -e "$receipt" ]]
echo "OK"
