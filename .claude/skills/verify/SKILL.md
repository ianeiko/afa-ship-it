---
name: verify
description: Check this checkout before saying "done". Runs the static checks, starts this checkout's own API and page beside any running dev servers, drives the page in Playwright MCP (click a day, screenshot, probe), reads the agent's trace and prints a fixed report. Offline by default; no key, no cost.
---

# /verify

Run every step, in order, even when one fails; a failure goes in the report.
Don't fix anything here: report it.

## 1. Static checks

```bash
cd backend && uv run ruff check . && uv run ruff format --check .
cd backend && uv run pytest -q
cd frontend && npx eslint . && NEXT_DIST_DIR=.next-verify npx next typegen && npx tsc --noEmit
```

`next typegen` writes the route types (`LayoutProps`) that `tsc` needs; a
fresh clone has none.

If `backend/.venv` or `frontend/node_modules` is missing, run `uv sync` or
`npm install` first.

## 2. Servers

```bash
.claude/skills/verify/scripts/servers.sh up
```

It prints `API=` and `PAGE=` on free ports, never 3000 or 8000, so dev
servers already running are left alone. The API is
`backend/tests/offline_app.py`: saved issues, the fixed day 2026-12-08, a
stand-in model that calls the real tools, and the store in memory.

Stay offline. Use `servers.sh up --live` (the real model, `OPENROUTER_API_KEY`,
costs money) only when the user asked for the real model by name.

## 3. The page in Playwright MCP

With the `playwright` MCP server (`.mcp.json`):

1. `browser_navigate` to the `PAGE` URL.
2. `browser_wait_for` the text `Worth a look`.
3. `browser_snapshot`, then `browser_click` the second day button in the
   "Issues" nav (not the pressed one), and `browser_wait_for` `Worth a look`
   again.
4. `browser_take_screenshot` with `fullPage: true` and
   `filename: ".verify/playwright/verify-<that day's date>.png"` (the whole
   path: a bare name lands in the repo root). Report where it landed.
5. `browser_evaluate` with exactly this function:

```js
() => {
  const d = document.querySelector(".digest");
  const items = d ? [...d.querySelectorAll("li")] : [];
  const marker = items.length ? getComputedStyle(items[0]).listStyleType : "-";
  const links = d ? d.querySelectorAll("a[href]").length : 0;
  const days = document.querySelectorAll('nav[aria-label="Issues"] button').length;
  return `bullets ${items.length} · marker ${marker} · links ${links} · days ${days}`;
}
```

Expect bullets 5 to 8, marker `disc`, links at least the bullets, days 5.
Anything else is a finding. Then `browser_close`.

## 4. Trace, stop, tree

```bash
.claude/skills/verify/scripts/servers.sh trace
.claude/skills/verify/scripts/servers.sh down
git status --porcelain
```

The trace lists each API request and, above it, the agent's tool calls
(`tool name(args) -> first line`). `down` always runs, even after a failure.

## 5. Report

Print this and nothing after it, one line per field, `ok` or what failed:

```
/verify report
Mode: offline (saved issues, day 2026-12-08, stand-in model, memory store)
Static: ruff ok · format ok · pytest <n> passed · eslint ok · tsc ok
Servers: page <PAGE> · api <API>
Page: opened <latest date>, clicked <date>, "Worth a look" shown
Probe: <the probe's string>
Screenshot: .verify/playwright/verify-<date>.png
Trace:
  <servers.sh trace output, as is>
Tree: clean | <git status lines>
Findings: none | <one line each>
```
