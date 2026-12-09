#!/usr/bin/env bash
# PostToolUse hook for Write and Edit: lint the one file Claude just changed.
# Ruff for backend .py, ESLint for frontend .ts/.tsx. On a failure the output
# goes to stderr and the exit code is 2, so Claude sees it and fixes it.
set -uo pipefail

file=$(jq -r '.tool_input.file_path // empty')
[[ -n "$file" && -f "$file" && "$file" != */node_modules/* ]] || exit 0
# The real path: ESLint skips a file reached through a symlink (/var on macOS).
file="$(cd "$(dirname "$file")" && pwd -P)/$(basename "$file")"

case "$file" in
  */backend/*.py)
    out=$(cd "${file%%/backend/*}/backend" && uv run --quiet ruff check "$file" 2>&1) ;;
  */frontend/*.ts | */frontend/*.tsx)
    out=$(cd "${file%%/frontend/*}/frontend" && npx --no-install eslint --no-warn-ignored --max-warnings 0 "$file" 2>&1) ;;
  *) exit 0 ;;
esac
status=$?

if [[ $status -ne 0 ]]; then
  printf 'Lint failed for %s:\n%s\n' "$file" "$out" >&2
  exit 2
fi
