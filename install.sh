#!/bin/bash
set -euo pipefail

usage() {
  echo "Usage: $0 [--check|--install|--uninstall]" >&2
  exit 2
}

(( $# <= 1 )) || usage
mode=--install
if (( $# == 1 )); then mode=$1; fi
case "$mode" in
  --check|--install|--uninstall) ;;
  *) usage ;;
esac

# Preserve newlines in the physical checkout path when comparing ownership.
case "$0" in
  */*) directory=${0%/*} ;;
  *) directory=. ;;
esac
root=$(CDPATH= cd -P -- "${directory:-/}" && printf '%s/' "$PWD")
root=${root%/}
codex_home=${CODEX_HOME:-"$HOME/.codex"}
agent_dir="$codex_home/agents"
skill_dir="$HOME/.agents/skills"

sources=("$root/codex/AGENTS.md")
targets=("$codex_home/AGENTS.md")
roles=(requirements engineering security test performance)

# Command substitution would strip trailing newlines from the link target.
points_to() {
  [[ -L "$1" ]] && readlink -n "$1" | cmp -s - <(printf '%s' "$2")
}

# A missing path and one hidden by an inaccessible ancestor look alike.
# For a new directory, check the ancestor that must accept the first mkdir.
check_directory() {
  local dir=$1 access=$2
  while [[ ! -e "$dir" && ! -L "$dir" ]]; do
    case "$dir" in
      */*) dir=${dir%/*}; dir=${dir:-/} ;;
      *) dir=. ;;
    esac
  done
  if [[ ! -d "$dir" || ! -x "$dir" || ( "$access" == write && ! -w "$dir" ) ]]; then
    echo "Cannot $access directory  $dir" >&2
    exit 1
  fi
}

# Bind each receipt to one checkout and the exact bytes installed.
agent_receipt() {
  local digest
  digest=$(shasum -a 256 < "$1") || return 1
  printf '%s  %s\n' "${digest%% *}" "$2"
}

agent_state() {
  local source=$1 target=$2 receipt=$3
  if [[ ! -L "$receipt" && ! -e "$receipt" ]]; then
    if points_to "$target" "$source"; then
      echo migrate
      return
    elif [[ ! -L "$target" && ! -e "$target" ]]; then
      echo absent
      return
    fi
  elif [[ -f "$receipt" && ! -L "$receipt" && -f "$target" && ! -L "$target" ]] &&
       agent_receipt "$target" "$source" | cmp -s - "$receipt"; then
    echo managed
    return
  fi
  echo conflict
}

# Stage both files beside the target. Never write through an existing link.
copy_agent() (
  local source=$1 target=$2 receipt=$3 expected=$4 stage
  stage=$(mktemp -d "$agent_dir/.agentfiles.XXXXXXXX")
  trap 'rm -f "$stage/copy" "$stage/receipt"; rmdir "$stage"' EXIT
  cat "$source" > "$stage/copy"
  agent_receipt "$stage/copy" "$source" > "$stage/receipt"
  if [[ $(agent_state "$source" "$target" "$receipt") != "$expected" ]]; then
    echo "Agent changed during installation. Preserving $target." >&2
    exit 1
  fi
  mv -f "$stage/copy" "$target"
  mv -f "$stage/receipt" "$receipt"
)

reviewer() {
  local name=$1 action=$2 source target receipt state
  source="$root/codex/agents/$name"
  target="$agent_dir/$name"
  receipt="$agent_dir/.$name.agentfiles"
  if [[ "$mode" != --uninstall && ( ! -f "$source" || ! -s "$source" || ! -r "$source" || -L "$source" ) ]]; then
    echo "Missing or invalid agent  $source" >&2
    exit 1
  fi

  state=$(agent_state "$source" "$target" "$receipt")
  if [[ "$state" == managed && "$mode" != --uninstall ]] && ! cmp -s "$source" "$target"; then
    state=update
  fi
  echo "$state  $target"
  case "$state:$action" in
    conflict:*)
      echo "Preserving $target. Check local edits and $receipt before retrying." >&2
      conflict=1 ;;
    *:--check)
      case "$state:$mode" in
        absent:--uninstall|managed:--install|managed:--check) ;;
        *) check_directory "$agent_dir" write ;;
      esac ;;
    managed:--uninstall) unlink "$target"; unlink "$receipt" ;;
    migrate:--uninstall) unlink "$target" ;;
    absent:--install|migrate:--install) copy_agent "$source" "$target" "$receipt" "$state" ;;
    update:--install) copy_agent "$source" "$target" "$receipt" managed ;;
  esac
}

# Check all destinations before changing anything.
conflict=0
for directory in "$codex_home" "$agent_dir" "$HOME/.agents" "$skill_dir"; do
  check_directory "$directory" search
done
if [[ -L "$agent_dir" ]]; then
  echo "Expected a real directory  $agent_dir" >&2
  exit 1
fi
command -v shasum >/dev/null || { echo "Missing shasum" >&2; exit 1; }

# Installed links still identify this checkout if a skill was removed upstream.
if [[ -d "$skill_dir" && ! -r "$skill_dir" ]]; then
  echo "Cannot list skills  $skill_dir" >&2
  exit 1
fi
retired=create-architectural-decision-record
for link in "$skill_dir"/*; do
  name=${link##*/}
  folder="$root/skills/$name"
  points_to "$link" "$folder" || continue
  if [[ "$name" == "$retired" && ! -e "$link" ]]; then
    check_directory "$skill_dir" write
  elif [[ "$mode" == --uninstall ]]; then
    sources+=("$folder")
    targets+=("$link")
  elif [[ ! -d "$folder" ]]; then
    echo "Missing skill  $folder/SKILL.md" >&2
    exit 1
  fi
done
if [[ "$mode" != --uninstall ]]; then
  [[ -f "${sources[0]}" && -s "${sources[0]}" && -r "${sources[0]}" ]] || { echo "Missing codex/AGENTS.md" >&2; exit 1; }
  for folder in "$root"/skills/*; do
    [[ -d "$folder" ]] || continue
    path="$folder/SKILL.md"
    [[ -f "$path" && -s "$path" && -r "$path" ]] || { echo "Missing or invalid skill  $path" >&2; exit 1; }
    sources+=("$folder")
    targets+=("$skill_dir/${folder##*/}")
  done
  (( ${#sources[@]} > 1 )) || { echo "No skills found" >&2; exit 1; }
fi

for role in "${roles[@]}"; do
  reviewer "$role-reviewer.toml" --check
done
for i in "${!targets[@]}"; do
  target=${targets[i]}
  source_path=${sources[i]}
  if points_to "$target" "$source_path"; then
    echo "linked  $target"
    if [[ "$mode" == --uninstall ]]; then check_directory "${target%/*}" write; fi
  elif [[ -e "$target" || -L "$target" ]]; then
    echo "unmanaged  $target" >&2
    conflict=1
  else
    echo "absent  $target"
    if [[ "$mode" != --uninstall ]]; then check_directory "${target%/*}" write; fi
  fi
done
# ADRs now belong to technical-documentation. Preserve other installations.
remove_retired_adr_link() {
  local link="$skill_dir/$retired"
  if [[ ! -e "$link" ]] && points_to "$link" "$root/skills/$retired"; then
    unlink "$link"
    echo "removed  $link"
  fi
}

if [[ "$mode" == --uninstall ]]; then
  for role in "${roles[@]}"; do
    reviewer "$role-reviewer.toml" --uninstall
  done
  for i in "${!targets[@]}"; do
    if points_to "${targets[i]}" "${sources[i]}"; then unlink "${targets[i]}"; fi
  done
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
for role in "${roles[@]}"; do
  reviewer "$role-reviewer.toml" --install
  if (( conflict )); then exit 1; fi
done
for i in "${!targets[@]}"; do
  target=${targets[i]}
  [[ -e "${sources[i]}" ]] || exit 1
  if [[ ! -L "$target" ]]; then
    ln -s "${sources[i]}" "$target"
    echo "created  $target"
  fi
done
remove_retired_adr_link
