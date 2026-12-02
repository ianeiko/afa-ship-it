#!/usr/bin/env bash
# PostToolUse hook: lint the one file Claude just edited. Exit 2 sends the
# tool's output back to Claude; anything else exits 0.
root="$(cd "$(dirname "$0")/../.." && pwd)"
file="$(jq -r '.tool_input.file_path // empty')"
rel="${file#"$root"/}"

case "$rel" in
  backend/*.py)
    cd "$root/backend" || exit 0
    out="$(uv run --quiet ruff check "$file" 2>&1 && uv run --quiet ruff format --check --diff "$file" 2>&1)" ;;
  frontend/components/*) exit 0 ;;
  frontend/*.ts | frontend/*.tsx)
    cd "$root/frontend" || exit 0
    out="$(npx --no-install eslint "$file" 2>&1)" ;;
  *) exit 0 ;;
esac

if [ $? -ne 0 ]; then
  echo "$out" >&2
  exit 2
fi
exit 0
