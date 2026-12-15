# ISSUE-1: A kit for reviewing

## Goal

Use `/pr` to get a draft PR with a review guide, results from a real
browser and the agent's tool calls. Use `/verify` on demand when you want
the same evidence without opening a PR.

## Starting state

`main` has a working app and tests that pass without a key. There is no
lint hook, Ruff config, Playwright, launch recipe or project `/verify`.
Without a recipe, Claude has to guess how to run two servers and may
take ports 3000 and 8000 or stop a developer's running app.

## Scope

In scope are a lint hook, an offline app and server script, a shared launch
recipe for `/run` and the new project `/verify`, Playwright tests, Playwright
MCP and a PR skill. Include the small app changes the kit needs (a log line
per tool call, `API_URL` and `NEXT_DIST_DIR` in `next.config.ts`).
Leave new features, deploys and CI for later.

Budget: 450 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Should the launch recipe ever start the real model, or stay offline
   unless I ask?

## Build in order

### 1. Get the offline app and browser working first

- `.claude/hooks/lint.sh` on `PostToolUse` for Write and Edit: Ruff for a
  `.py` file, ESLint for a `.ts`/`.tsx` file, that one file only. On a
  failure it prints the output to stderr and exits 2, so Claude sees it. It
  reads the hook's JSON input with `jq`.
- `backend/tests/offline_app.py` uses saved issues, a fixed day (2026-12-08),
  a stand-in model that calls the real tools, and the store in memory.
  No key, no cost.
- `scripts/servers.sh up|down|trace`: this checkout's own API (the offline
  app) and page on free ports beside any dev servers already running (Next
  16 refuses a second `next dev` in one folder, so build into
  `NEXT_DIST_DIR=.next-verify`); `trace` prints each request and its tool
  calls. `down` stops only what `up` started. Print `PAGE_URL` and `API_URL`
  and write them to `.verify/urls`. Send the page's `/api/*` requests through
  Next's rewrite to `API_URL`. Ignore `.verify/` and `.next-verify/` in git.
- Add two scripts in `frontend/package.json`. Use `next typegen && tsc --noEmit`
  for `npm run typecheck` and `playwright test` for `npm run check`.
- `frontend/tests/digest.spec.ts` with `@playwright/test` pinned to an exact
  version (`PAGE_URL=<page> npm run check`): opens the page, switches to
  another issue, and fails unless there are 5 day buttons, 5 to 8 bullets,
  each with a visible `disc` marker, and links with an `href`. It saves a
  screenshot in `.verify/playwright/`.
- Configure `.mcp.json` with `@playwright/mcp` pinned to an exact version,
  headless and isolated, with output in `.verify/playwright`.

Before generating a skill, run `scripts/servers.sh up`. Use its printed
`PAGE_URL` for the three Playwright tests and open that URL in Playwright
MCP. Confirm the Dec 7 card loads. If Claude Code cannot see the new MCP
server, enable it and restart the session. Close the browser, read the
trace and stop the helper even if a check fails. Fix failures before generating the recipe.

### 2. Generate one launch recipe

Now give `/run-skill-generator` the following instructions.

> Write `.claude/skills/run-tldr-digest/SKILL.md`. Use the existing
> `scripts/servers.sh up`, `trace` and `down` and the configured Playwright
> MCP. Keep it offline. Use the printed page URL and the app's real API
> proxy. Do not create another launcher, Python driver or browser setup.
> Open Dec 7, click the third day and wait for “@tldr_ai · Thu, Dec 3”.
> Save a full-page screenshot in `.verify/playwright/`. Close the browser,
> read the tool trace and stop your servers, even on failure.

Check the generated files. Keep one `run-*` recipe. Leave judgments about
the change to `/verify`.

### 3. Build the review workflow

- Write `.claude/skills/verify/SKILL.md` to override Claude Code's bundled
  `/verify` on purpose. Run Ruff lint and format checks, pytest, ESLint and
  `NEXT_DIST_DIR=.next-verify npm run typecheck`. Use the recipe to launch once,
  run the page tests on `PAGE_URL`, then open the page in Playwright MCP.
  Click another day, wait for the card's date, take a full-page screenshot,
  probe the bullets, marker, links and day buttons, and check the requested
  change. Keep going after failures. Always close the browser, capture the
  trace and stop the servers, even on failure. Print a fixed report with the
  results, URLs, observations, probe values, screenshot paths, trace, cleanup,
  git status and findings. Document the project skill in `AGENTS.md`.
- `.claude/skills/pr/SKILL.md` uses one `/verify` report for the draft PR's
  review guide (look here first, what I'd question, how it was checked).
  Include commands and results, page observations and the trace. Attach
  the screenshots with `gh pr edit <n> --attach <png>`.

## Acceptance checks

- Run `/run` for Dec 3. The card and pressed button show “Thu, Dec 3”.
  Expect five days and six linked bullets with `disc` markers. Open the
  screenshot and find `today` and `fetch_issue` in the fresh run's trace.
- Ruff, ESLint, `tsc` and pytest pass.
- Writing an unused `import os` into a backend file makes the hook block
  with Ruff's `F401`.
- From a fresh clone with dependencies installed and `npm run dev` on
  :3000, the project `/verify` produces the report with passing page checks,
  screenshots and tool calls. The dev server stays up and `git status`
  shows no new changes from verification.
- Remove the CSS line that gives the digest its bullets. Run `/verify`.
  The marker test fails, the bullet count still passes and the report
  includes the failure and cleanup. Restore the line and check again.
- Check that `/pr` uses one report per change and scenario. It must not
  repeat the same checks or attach screenshots from an earlier change.
- Report the changed-line count from `AGENTS.md`.
