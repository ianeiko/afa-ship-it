# ISSUE-1: A kit for reviewing

## Goal

Claude sees what you would see before it says "done": its own lint failures
as it edits, the running page in a real browser, and the agent's tool calls.
Every PR after this one comes with a short review guide and a screenshot.

## Starting state

`main`: the app works locally; tests pass with no key. No lint hook, no
launch recipe, no page checks, no Playwright, no Ruff config. Claude Code's
own `/run` and `/verify` have to guess how to start this app (two servers,
a key, a database): a guessing run may stub the model, take ports 3000 and
8000, or stop every `next dev` on the machine. Per Claude Code's docs, it
may also record what worked as `.claude/skills/verify/SKILL.md`, which then
replaces the built-in `/verify`.

## Scope

In: a lint hook; a script that starts this checkout's own offline API and
page; an offline app; a launch recipe for Claude Code's own `/run` and
`/verify`; page checks in Playwright; Playwright MCP; a PR skill. Small app
changes the kit needs (a log line per tool call, `API_URL` and
`NEXT_DIST_DIR` in `next.config.ts`).
Out: a project `/verify` (no `.claude/skills/verify/`), new features,
deploys, CI.

Budget: 450 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Should the launch recipe ever start the real model, or stay offline
   unless I ask?

## Build

- `.claude/hooks/lint.sh` on `PostToolUse` for Write and Edit: Ruff for a
  `.py` file, ESLint for a `.ts`/`.tsx` file, that one file only. On a
  failure it prints the output to stderr and exits 2, so Claude sees it. It
  reads the hook's JSON input with `jq`.
- `backend/tests/offline_app.py`: the app with saved issues, a fixed day, a
  stand-in model that calls the real tools, and the store in memory. No
  key, no cost.
- `scripts/servers.sh up|down|trace`: this checkout's own API (the offline
  app) and page on free ports beside any dev servers already running (Next
  16 refuses a second `next dev` in one folder, so build into
  `NEXT_DIST_DIR=.next-verify`); `trace` prints each request and its tool
  calls; `down` stops only what `up` started.
- `frontend/tests/digest.spec.ts` with `@playwright/test` pinned to an exact
  version (`PAGE_URL=<page> npm run check`): opens the page, switches to
  another issue, and fails unless there are 5 day buttons, 5 to 8 bullets,
  each with a visible `disc` marker, and links with an `href`. It saves a
  screenshot in `.verify/playwright/`.
- The launch recipe: run `/run-skill-generator` so it writes
  `.claude/skills/run-<name>/SKILL.md`, telling it to launch with
  `scripts/servers.sh up` (offline), drive the page in Playwright MCP, read
  the trace and stop with `scripts/servers.sh down`. Read what it wrote. It
  says how to start and drive the app; it doesn't judge the change.
- `.mcp.json` with `@playwright/mcp` pinned to an exact version, headless,
  isolated, output in `.verify/playwright`.
- `.claude/skills/pr/SKILL.md`: runs the static checks and the page checks,
  then `/verify`, and opens a draft PR whose body is the review guide (look
  here first, what I'd question, how it was checked: the commands and their
  results, what `/verify` saw, the trace). It attaches the screenshots with
  `gh pr edit <n> --attach <png>`.

## Acceptance checks

- Ruff, ESLint, `tsc` and pytest pass.
- Writing an unused `import os` into a backend file makes the hook block
  with Ruff's `F401`.
- From a fresh clone, with `npm run dev` already on :3000: the page checks
  pass, `/verify` starts the app through the recipe and drives the page,
  `npm run dev` is still up afterwards, and there is no
  `.claude/skills/verify/` and nothing else new in `git status`.
- With the CSS line that gives the digest's list its bullets removed, the
  page checks fail on the marker while the bullet count still passes; with
  the line back, they pass.
- Report the changed-line count from `AGENTS.md`.
