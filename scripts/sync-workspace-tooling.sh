#!/usr/bin/env bash
# Sync the Solo tooling into the workspace template.
#
# `.claude/` (commands, skills, agents, workflows, hooks) is the SOURCE OF TRUTH.
# The workspace template bundles a full copy so a scaffolded product is
# self-contained. After editing any tooling under .claude/, run this to mirror it
# into workspace/.claude/ and commit both.
#
# Usage:  scripts/sync-workspace-tooling.sh [--check]
#   --check : exit non-zero if the workspace copy is out of date (for CI), no writes.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/.claude"
DST="$ROOT/workspace/.claude"

# What a workspace needs to run the pipeline. The framework's own root CLAUDE.md
# is NOT copied — the workspace has its own operating manual.
DIRS=(commands skills agents workflows hooks)
FILES=(.solo-version)

check=0
[[ "${1:-}" == "--check" ]] && check=1

sync_one() {
  local rel="$1" src="$SRC/$1" dst="$DST/$1"
  if [[ $check -eq 1 ]]; then
    if ! diff -rq "$src" "$dst" >/dev/null 2>&1; then
      echo "OUT OF DATE: workspace/.claude/$rel differs from .claude/$rel" >&2
      return 1
    fi
  else
    rm -rf "$dst"
    mkdir -p "$(dirname "$dst")"
    cp -r "$src" "$dst"
  fi
}

rc=0
mkdir -p "$DST"
for d in "${DIRS[@]}"; do sync_one "$d" || rc=1; done
for f in "${FILES[@]}"; do
  if [[ $check -eq 1 ]]; then
    diff -q "$SRC/$f" "$DST/$f" >/dev/null 2>&1 || { echo "OUT OF DATE: workspace/.claude/$f" >&2; rc=1; }
  else
    cp "$SRC/$f" "$DST/$f"
  fi
done

if [[ $check -eq 1 ]]; then
  [[ $rc -eq 0 ]] && echo "workspace/.claude is in sync with .claude" || echo "run: scripts/sync-workspace-tooling.sh" >&2
else
  echo "synced .claude/{$(IFS=,; echo "${DIRS[*]}")} + ${FILES[*]} -> workspace/.claude/ (README.md preserved)"
fi
exit $rc
