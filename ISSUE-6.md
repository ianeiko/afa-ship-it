# ISSUE-6: Live

## Goal

The app runs on Vercel from this repo: the page and the API as one project,
the key set on Vercel and nowhere in git, and a health route that says which
commit is live.

## Starting state

`step-5`: the app works locally with the model. The key is read in
`backend/agent.py` from `backend/.env`. No Vercel config.

## Scope

In: one settings module, `vercel.json`, `GET /api/health`, linking the
project, the key on Vercel, one deploy. I run `vercel login`; you do the
rest with the Vercel CLI.
Out: new features, tests around the model (ISSUE-7).

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Deploy a preview (`vercel deploy`) or production (`vercel deploy --prod`)?
2. Link to a new Vercel project, or to one I name?

## Build

- `backend/settings.py`: the one place that reads the environment. It loads
  `backend/.env` if there is one (locally; on Vercel there is none) and gives
  `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` (default `openai/gpt-6-luna`) and
  the version: the first 7 characters of `VERCEL_GIT_COMMIT_SHA` if set and
  not empty, else `dev`. A missing key raises an error that names the
  variable and never its value. `agent.py` and `assist.py` read their
  settings from here and nowhere else.
- `GET /api/health` → `{"ok": true, "version": "..."}`. It must not need the
  key.
- `vercel.json` at the repo root, one project with two services:

  ```json
  {
    "$schema": "https://openapi.vercel.sh/vercel.json",
    "services": {
      "frontend": { "root": "frontend/" },
      "backend": { "root": "backend/", "entrypoint": "main:app" }
    },
    "rewrites": [
      { "source": "/api/(.*)", "destination": { "service": "backend" } },
      { "source": "/(.*)", "destination": { "service": "frontend" } }
    ]
  }
  ```

  Locally the page still reaches the API through `next.config.ts`; on Vercel
  the rewrite above does it.
- The key on Vercel, set by you through the CLI every time, even if the
  project already has one (`--force` overwrites it, so a stale key never
  survives). Pipe the value from `backend/.env` straight into the command:

  ```bash
  grep '^OPENROUTER_API_KEY=' backend/.env | cut -d= -f2- \
    | vercel env add OPENROUTER_API_KEY preview,production --sensitive --force
  ```

  Never open, print or `cat` `backend/.env`, and never put the value on a
  command line: it must appear in no output and no log. A key lives in three
  places: `backend/.env` (local), Preview and Production. List the last two
  with `vercel env ls`; a sensitive variable shows as `Secret`, and nobody
  can read it back, not even you.
- Link with `vercel link`. It writes `.vercel/` and a root `.env.local`
  (holding a Vercel token) and may append lines to `.gitignore`; the root
  `.gitignore` already ignores both, so drop any lines it appends.
- Deploy with `< /dev/null` on the end of the `vercel deploy` command;
  without a terminal it hangs after the upload otherwise. A preview is
  behind Vercel's login: reach it with
  `vercel curl <path> --deployment <url>`.

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass.
- `git ls-files | grep -E '\.env$|\.env\.local|\.vercel'` prints nothing.
- `grep -rn OPENROUTER_API_KEY backend --include=*.py` shows only
  `backend/settings.py`.
- `vercel env ls` lists `OPENROUTER_API_KEY` as `Secret` for Preview and
  Production. Its date column shows when the variable was first created;
  `vercel env ls --format json` shows the overwrite in `updatedAt`.
- On the deploy (`vercel curl` for a preview):
  - `/api/health` gives `ok: true` and a version;
  - `POST /api/config` with `{"picks":{"print":"b"}}` gives a config with
    `T20`;
  - `POST /api/explain` with `{"cardId":"print"}` gives an explanation with
    `T201` in `rules`.
- Report the deploy URL and the changed-line count from `AGENTS.md`.
