#!/usr/bin/env bash
# PostToolUse on Write and Edit: lint the one file Claude just wrote.
# Ruff for backend .py, ESLint for frontend .ts/.tsx. On a failure the output
# goes to stderr and the exit code is 2, so Claude sees it and fixes it.
file="$(jq -r '.tool_input.file_path // empty')"
root="$(cd "$(dirname "$0")/../.." && pwd)"
case "$file" in
  "$root"/backend/*.py) cd "$root/backend" && out="$(uv run --quiet ruff check "$file" 2>&1)" ;;
  "$root"/frontend/*.ts | "$root"/frontend/*.tsx)
    cd "$root/frontend" && out="$(npx --no-install eslint "$file" 2>&1)" ;;
  *) exit 0 ;;
esac || { echo "$out" >&2; exit 2; }
