---
name: run-tldr-digest
description: Launch, drive and screenshot the TLDR AI digest offline. Use to run the app, click an issue or read tool calls, including for /run and the project's /verify.
---

# Run this checkout's app

This recipe handles launch and browser controls. The project [`/verify`](../verify/SKILL.md)
decides what to check and when to close the browser and stop the servers.

From the repo root, set up once with `(cd backend && uv sync)`,
`(cd frontend && npm ci)` and `(cd frontend && npx playwright install chromium)`.
Keep evidence under `.verify/` (ignored by git). Never open `backend/.env`.

## Launch

Use only `scripts/servers.sh up`. It starts the offline FastAPI app
(`backend/tests/offline_app.py`, saved issues, day 2026-12-08, a stand-in
model calling the real tools, memory store) and the Next.js page on free
ports. No real model, key or cost. Leave :3000, :8000 and all other servers
alone. Next uses `frontend/.next-verify` so a dev server can keep using `.next`.

`up` waits for both servers and prints `PAGE_URL` and `API_URL`. The page
proxies `/api/*` to the API. Another `up` returns the same URLs. See
`.verify/urls`, `.verify/api.log` and `.verify/page.log`.

## Drive the page

Use Playwright MCP (`playwright` in `.mcp.json`, headless and isolated).

1. `browser_navigate` to `PAGE_URL`. Use `browser_wait_for` with
   `text: "@tldr_ai · Mon, Dec 7"`. Waiting for the loading text to vanish
   can return before it appears.
2. `browser_snapshot` shows five buttons in the Issues nav, the first
   pressed, and six linked stories. Use `browser_click` on the third
   ("Thu, Dec 3"). Wait for `@tldr_ai · Thu, Dec 3`, then snapshot again.
3. `browser_take_screenshot` with `fullPage: true` and
   `filename: ".verify/playwright/<name>.png"`. A bare name lands in the
   repo root. Run any requested probes before `browser_close`.

For scripted page checks while the servers are up, run
`(. .verify/urls && cd frontend && PAGE_URL="$PAGE_URL" npm run check)`.
Three tests cover the buttons, links, bullet count and visible disc markers.
The first saves `.verify/playwright/digest.png`.

## Finish

Even on failure, close the browser, run `scripts/servers.sh trace`, then
`scripts/servers.sh down`. Only stop servers through this helper.
The trace shows each API request and, for each new digest, `tool today {}`
and `tool fetch_issue {'date': ...}`. Repeat visits read from memory.

If Turbopack keeps serving stale CSS after a revert, restart with
`scripts/servers.sh down && scripts/servers.sh up` and use the new URLs.
