---
name: run-tldr-digest
description: Start, run, drive and screenshot the TLDR AI digest page (Next.js page + FastAPI API) offline, with no key. Use when asked to run or start the app, open the page, click an issue, take a screenshot, read the API's requests and tool calls, or when /run or /verify needs to launch this app.
---

How to start this checkout's app and drive its page. It doesn't judge the
change; it gets you to a running page. Paths are relative to the repo root.

The app is two servers: the API (`backend/`, FastAPI) and the page
(`frontend/`, Next.js, which proxies `/api/*` to the API).
`scripts/servers.sh` is the only way to launch them here. It starts the
**offline app** (`backend/tests/offline_app.py`: saved issues, a fixed day
of 2026-12-08, a stand-in model that calls the real tools, digests in
memory) on free ports, beside any `npm run dev` already on :3000.

## Rules

- Launch only with `scripts/servers.sh up`. Never run uvicorn, `next dev`
  or `npm run dev` yourself, never take :3000 or :8000, never kill a
  server `up` didn't start (no `pkill`, no `lsof ... | xargs kill`).
- Offline only. Don't use the real model or `backend/.env` unless the user
  asks for the real model by name.
- Don't write `.claude/skills/verify/` or any other new file in the repo.
  Everything you make goes under `.verify/` (git ignores it).

Setup once per clone: `cd backend && uv sync`, `cd frontend && npm install`.

## Run (agent path)

```bash
scripts/servers.sh up      # waits until both answer, then prints:
# PAGE_URL=http://localhost:55841
# API_URL=http://127.0.0.1:55840
```

`up` again while they run prints the same URLs. The URLs are also in
`.verify/urls`; logs in `.verify/api.log` and `.verify/page.log`.

Drive the page with the Playwright MCP server `playwright` (`.mcp.json`:
headless, isolated). The page opens on the latest issue (Mon, Dec 7) and
has an `Issues` nav with five day buttons. One flow that worked:

1. `browser_navigate` to PAGE_URL.
2. `browser_snapshot`: the `Issues` nav has 5 buttons; the first is
   pressed; the card holds a bulleted list of six linked stories.
3. `browser_click` the third button ("Thu, Dec 3"), then `browser_snapshot`:
   that button is pressed and the list is the Dec 3 issue.
4. `browser_take_screenshot` with `filename: ".verify/playwright/<name>.png"`
   and `fullPage: true`.
5. Optional: `browser_evaluate` with
   `() => getComputedStyle(document.querySelector('.digest li')).listStyleType`
   (`"disc"` when the bullets render).
6. `browser_close`.

Then read what the API did and stop:

```bash
scripts/servers.sh trace   # each /api request and the tool calls behind it
scripts/servers.sh down    # stops only what `up` started
```

`trace` shows uvicorn's `GET /api/...` lines and, before each digest
written, `tool today {}` and `tool fetch_issue {'date': ...}`. A day is
written once, then served from memory with no tool lines.

## Page checks (scripted)

```bash
cd frontend && PAGE_URL=<PAGE_URL from up> npm run check
```

Three Playwright tests (day buttons and links, 5 to 8 bullets, a visible
disc marker per bullet). Screenshot: `.verify/playwright/digest.png`.

## Gotchas

- **A bare screenshot filename lands in the repo root**, not in the MCP
  output dir, and shows up in `git status`. Always pass
  `.verify/playwright/<name>.png`.
- **The page doesn't pick up a CSS change that is undone.** After removing
  and restoring a line in `frontend/app/globals.css`, Turbopack kept
  serving the stylesheet without it (even after `touch`). Run
  `scripts/servers.sh down && scripts/servers.sh up` after reverting CSS.
- **Two `next dev` in one folder:** Next 16 refuses the second one on the
  same build folder. `servers.sh` builds into `frontend/.next-verify`
  (`NEXT_DIST_DIR`), which is why `npm run dev` on :3000 can keep running.
- **Wait for the day's text, not for the loading text to go.** The
  offline API answers in about 150 ms, so `browser_wait_for` with
  `textGone: "Reading the issue…"` returns before it ever shows. Wait for
  `text: "@tldr_ai · Thu, Dec 3"` (the day you clicked) instead.
