#!/usr/bin/env bash
# This checkout's own API and page for /verify, on free ports beside any dev
# servers already running. State and logs live in .verify/ (git ignores it).
#
#   servers.sh up [--live]   start them; prints PAGE=... and API=...
#   servers.sh trace         each API request and the agent's tool calls
#   servers.sh down          stop them
#
# The API is the offline app (saved issues, a stand-in model, no key, no
# cost). --live runs the real app and model instead: only when asked for.
set -euo pipefail

root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
state="$root/.verify"
mkdir -p "$state"

free_port() {
  python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}

wait_for() {  # url, seconds
  for _ in $(seq "$2"); do
    curl -sf -o /dev/null "$1" && return 0
    sleep 1
  done
  echo "Not up after $2s: $1" >&2
  return 1
}

up() {
  down >/dev/null 2>&1 || true
  local target=tests.offline_app:app
  [[ "${1:-}" == "--live" ]] && target=main:app
  local api page
  api=$(free_port)
  page=$(free_port)
  set -m  # each server in its own process group, so `down` stops all of it
  (cd "$root/backend" && exec uv run uvicorn "$target" --host 127.0.0.1 --port "$api") \
    >"$state/api.log" 2>&1 &
  echo "$! $api" >"$state/api.pid"
  (cd "$root/frontend" && NEXT_DIST_DIR=.next-verify API_URL="http://127.0.0.1:$api" \
    exec ./node_modules/.bin/next dev --hostname 127.0.0.1 --port "$page") \
    >"$state/page.log" 2>&1 &
  echo "$! $page" >"$state/page.pid"
  set +m
  wait_for "http://127.0.0.1:$api/api/issues" 60
  wait_for "http://127.0.0.1:$page/" 120
  echo "API=http://127.0.0.1:$api ($target)"
  echo "PAGE=http://127.0.0.1:$page"
}

down() {
  for name in page api; do
    [[ -f "$state/$name.pid" ]] || continue
    read -r pid port <"$state/$name.pid"
    kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
    sleep 1
    lsof -ti "tcp:$port" -sTCP:LISTEN | xargs kill -TERM 2>/dev/null || true
    rm -f "$state/$name.pid"
    echo "stopped $name (port $port)"
  done
}

trace() {
  # Tool lines are logged as the agent runs; the request line when it is answered.
  grep -E '"GET /api/|INFO: +(digest|tool) ' "$state/api.log" \
    | sed -E 's/^INFO: +//; s/^[0-9.:]+ - "([A-Z]+ [^ ]+) HTTP[^"]*" /\1 /; s/^(digest|tool)/  \1/'
}

case "${1:-}" in
  up) up "${2:-}" ;;
  down) down ;;
  trace) trace ;;
  *) echo "usage: $0 up [--live] | trace | down" >&2; exit 64 ;;
esac
