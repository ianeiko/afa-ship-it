# ISSUE-1: A kit for reviewing

## Goal

Claude sees what you would see before it says "done": its own lint failures
as it edits, the running page in a real browser, and the agent's tool calls.
Every PR after this one comes with a short review guide and a screenshot.

## Starting state

`digest-main`: the app works locally; tests pass with no key. No lint hook,
no `/verify`, no Playwright, no Ruff config.

## Scope

In: a lint hook, a `/verify` project skill with its helper script and an
offline app, Playwright MCP, a PR skill. Small app changes that the kit
needs (a log line per tool call, `API_URL` and `NEXT_DIST_DIR` in
`next.config.ts`).
Out: new features, deploys, CI.

Budget: 450 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Should `/verify` ever call the real model, or stay offline unless I ask?

## Build

- `.claude/hooks/lint.sh` on `PostToolUse` for Write and Edit: Ruff for a
  `.py` file, ESLint for a `.ts`/`.tsx` file, that one file only. On a
  failure it prints the output to stderr and exits 2, so Claude sees it. It
  reads the hook's JSON input with `jq`.
- `.claude/skills/verify/SKILL.md` and `scripts/servers.sh up|down|trace`:
  static checks; this checkout's own API and page on free ports beside any
  dev servers already running (Next 16 refuses a second `next dev` in one
  folder, so build into `NEXT_DIST_DIR=.next-verify`); the page in
  Playwright MCP (open it, click a day, wait for "Worth a look",
  screenshot, a `browser_evaluate` probe that counts bullets, links with an
  `href` and day buttons); the trace (each request and its tool calls); a
  fixed report.
- `backend/tests/offline_app.py`: the app with saved issues, a fixed day, a
  stand-in model that calls the real tools, and the store in memory. No
  key, no cost.
- `.mcp.json` with `@playwright/mcp` pinned to an exact version, headless,
  isolated, output in `.verify/playwright`.
- `.claude/skills/pr/SKILL.md`: opens a draft PR whose body is the review
  guide (look here first, what I'd question, how it was checked, the
  `/verify` report) and attaches the screenshots with
  `gh pr edit <n> --attach <png>`.

## Acceptance checks

- Ruff, ESLint, `tsc` and pytest pass; the tree is clean after `/verify`.
- Writing an unused `import os` into a backend file makes the hook block
  with Ruff's `F401`.
- `/verify` from a fresh clone, with `npm run dev` already on :3000,
  produces its report: probe numbers, a screenshot path, the trace.
- With one CSS line removed so the list loses its bullets, the probe shows
  `marker none`.
- Report the changed-line count from `AGENTS.md`.
