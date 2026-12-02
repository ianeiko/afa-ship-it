# ISSUE-2: Rules

## Goal

Set the rules Claude must pass before you read a diff: the repo's own Ruff
and ESLint config, a hook that shows Claude its lint failures the moment it
edits a file, and a project `verify` skill that checks a change the same way
every time.

## Starting state

`step-1`: three API routes and one card on the page. No lint config, no
tests, no `.claude/` folder.

## Scope

In: lint and format config, the dev tools that run it, one hook, one skill,
one test, and the fixes the new rules ask for.
Out: new features. The config builder stays as it is (ISSUE-3 grows it).

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Does the hook block on formatting too (`ruff format --check`), or only on
   lint (`ruff check`)?
2. Which ESLint rule do we add on top of Next.js's own: `no-console` as an
   error, or nothing?

## Build

- `backend/ruff.toml`: the app's own happy path. Write it from the
  recommended option of every card in `backend/data/cards.json`, applying
  each option's `extendSelect`, `ignore` and `settings` as
  `backend/data/README.md` describes. The result: `line-length = 88`;
  under `[lint]`, `extend-select = ["B", "C4", "E1", "E4", "E7", "E9", "F",
  "UP", "W"]`; under `[format]`, `quote-style = "double"` and
  `docstring-code-format = false`.
- Dev tools in `backend`: `uv add --dev ruff==0.17.6 pytest httpx`. One test
  in `backend/tests/` that calls `POST /api/config` through FastAPI's
  `TestClient` and checks the returned text.
- ESLint: add the rule from "ask me first" to `frontend/eslint.config.mjs`.
- A Claude Code hook in `.claude/settings.json`: `PostToolUse`, matcher
  `Edit|Write`. It runs a script in `.claude/hooks/` that reads the hook's
  JSON from stdin, takes `tool_input.file_path`, and lints only that file:
  Ruff for `backend/**/*.py`, ESLint for `frontend/**/*.ts(x)` outside
  `frontend/components/`. On a failure it prints the tool's output to stderr
  and exits 2, which Claude Code sends back to Claude. Anything else exits 0.
  Use the `update-config` skill for the settings format.
- A project skill `.claude/skills/verify/SKILL.md` named `verify`. It
  replaces Claude Code's bundled `/verify`. Its steps, in order: the static
  checks below; start both servers (`AGENTS.md`); run the current issue's
  acceptance checks; stop the servers. Keep it under 40 lines.
- Run `ruff format` and `ruff check --fix` over `backend/` and fix what is
  left, so every check passes.

Static checks, which the skill runs and the acceptance checks repeat:

```bash
cd backend && uv run ruff check && uv run ruff format --check && uv run pytest -q
cd frontend && npx next typegen && npx tsc --noEmit && npm run lint
```

(`next typegen` writes the route types `tsc` needs on a fresh install.)

## Acceptance checks

- The static checks above all pass.
- The hook catches a lint failure:

  ```bash
  printf 'import os\n' > backend/scratch.py
  echo '{"tool_input":{"file_path":"'"$PWD"'/backend/scratch.py"}}' | <the hook command from .claude/settings.json>
  echo "exit $?"     # 2, and F401 in the output
  rm backend/scratch.py
  ```

- In a new `claude` session in this folder, `/verify` runs the project skill
  (it names the static checks above), and passes.
- Report the changed-line count from `AGENTS.md`.
