#!/usr/bin/env bash
# This checkout's own API and page, offline (saved issues, a stand-in model,
# no key, no cost), on free ports beside any dev servers already running.
#
#   scripts/servers.sh up      start both; prints PAGE_URL and API_URL
#   scripts/servers.sh trace   each API request and the tool calls it made
#   scripts/servers.sh down    stop only what `up` started
#
# The page builds into frontend/.next-verify: Next refuses a second
# `next dev` on one build folder, so `npm run dev` on .next keeps running.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
state="$root/.verify"
mkdir -p "$state"

free_port() {
  python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}

alive() { [[ -f "$state/$1.pid" ]] && kill -0 "$(cat "$state/$1.pid")" 2>/dev/null; }

wait_for() { # url, log, name
  for _ in $(seq 1 120); do
    curl -sf -o /dev/null "$1" && return 0
    sleep 0.5
  done
  echo "$3 did not answer at $1; its log:" >&2
  tail -20 "$2" >&2
  return 1
}

stop_tree() { # a process and every process under it
  local child
  for child in $(pgrep -P "$1" 2>/dev/null); do stop_tree "$child"; done
  kill "$1" 2>/dev/null || true
}

up() {
  if alive api && alive page; then
    cat "$state/urls"
    return
  fi
  down >/dev/null
  local api_port page_port
  api_port="$(free_port)"
  page_port="$(free_port)"
  (cd "$root/backend" && exec nohup uv run uvicorn tests.offline_app:app \
    --host 127.0.0.1 --port "$api_port") </dev/null >"$state/api.log" 2>&1 &
  echo $! >"$state/api.pid"
  (cd "$root/frontend" && API_URL="http://127.0.0.1:$api_port" NEXT_DIST_DIR=.next-verify \
    exec nohup node_modules/.bin/next dev --port "$page_port") </dev/null >"$state/page.log" 2>&1 &
  echo $! >"$state/page.pid"
  printf 'PAGE_URL=http://localhost:%s\nAPI_URL=http://127.0.0.1:%s\n' \
    "$page_port" "$api_port" >"$state/urls"
  wait_for "http://127.0.0.1:$api_port/api/issues" "$state/api.log" "The API"
  wait_for "http://localhost:$page_port/" "$state/page.log" "The page"
  cat "$state/urls"
}

down() {
  local name
  for name in page api; do
    if alive "$name"; then stop_tree "$(cat "$state/$name.pid")"; fi
    rm -f "$state/$name.pid"
  done
  rm -f "$state/urls"
  echo "stopped this checkout's offline API and page"
}

trace() {
  grep -aE '"GET /api/|^tool ' "$state/api.log" 2>/dev/null || echo "no requests yet" >&2
}

case "${1:-}" in
  up) up ;;
  down) down ;;
  trace) trace ;;
  *) echo "usage: scripts/servers.sh up|down|trace" >&2; exit 2 ;;
esac
