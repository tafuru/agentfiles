#!/bin/bash
set -euo pipefail

root=$(cd "$(dirname "$0")" && pwd -P)
codex_home=${CODEX_HOME:-"$HOME/.codex"}
agent_dir="$codex_home/agents"
skill_dir="$HOME/.agents/skills"
mode=${1:---install}
case "$mode" in
  --check|--install|--uninstall) ;;
  *) echo "Usage: $0 [--check|--install|--uninstall]" >&2; exit 2 ;;
esac

sources=("$root/codex/AGENTS.md")
targets=("$codex_home/AGENTS.md")
for role in requirements engineering security test performance; do
  path="$root/codex/agents/$role-reviewer.toml"
  if [[ "$mode" != --uninstall && ( ! -f "$path" || ! -s "$path" ) ]]; then
    echo "Missing or empty agent  $path" >&2
    exit 1
  fi
  sources+=("$path")
  targets+=("$agent_dir/${path##*/}")
done
for path in "$root"/skills/*/SKILL.md; do
  [[ -f "$path" ]] || { echo "No skills found" >&2; exit 1; }
  folder=${path%/SKILL.md}
  sources+=("$folder")
  targets+=("$skill_dir/${folder##*/}")
done

# Check all destinations before creating any links.
conflict=0
if [[ "$mode" != --uninstall ]]; then
  for directory in "$codex_home" "$agent_dir" "$HOME/.agents" "$skill_dir"; do
    if [[ ( -L "$directory" || -e "$directory" ) && ! -d "$directory" ]]; then
      echo "Not a directory  $directory" >&2
      exit 1
    fi
  done
  [[ -s "${sources[0]}" ]] || { echo "Missing codex/AGENTS.md" >&2; exit 1; }
fi
for i in "${!targets[@]}"; do
  target=${targets[i]}
  source_path=${sources[i]}
  if [[ -L "$target" && $(readlink "$target") == "$source_path" ]]; then
    echo "linked  $target"
    if [[ "$mode" == --uninstall ]]; then unlink "$target"; fi
  elif [[ -e "$target" || -L "$target" ]]; then
    echo "unmanaged  $target" >&2
    conflict=1
  else
    echo "absent  $target"
  fi
done
# ADRs now belong to technical-documentation. Preserve other installations.
remove_retired_adr_link() {
  local name=create-architectural-decision-record
  local link="$skill_dir/$name"
  if [[ -L "$link" && ! -e "$link" && $(readlink "$link") == "$root/skills/$name" ]]; then
    unlink "$link"
    echo "removed  $link"
  fi
}

if [[ "$mode" == --uninstall ]]; then
  remove_retired_adr_link
  exit 0
fi
if [[ -s "$codex_home/AGENTS.override.md" ]]; then
  echo "AGENTS.override.md takes precedence over AGENTS.md" >&2
  conflict=1
fi
if (( conflict )); then exit 1; fi
if [[ "$mode" == --check ]]; then exit 0; fi
mkdir -p "$agent_dir" "$skill_dir"
for i in "${!targets[@]}"; do
  target=${targets[i]}
  [[ -e "${sources[i]}" ]] || exit 1
  if [[ ! -L "$target" ]]; then
    ln -s "${sources[i]}" "$target"
    echo "created  $target"
  fi
done
remove_retired_adr_link
