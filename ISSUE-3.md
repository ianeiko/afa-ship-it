# ISSUE-3: Live

## Goal

The app runs on Vercel from this repo: page and API as one project, the key
and the database set on Vercel and nowhere in git, and a health route that
says which commit is live.

## Starting state

`step-2`: the app works locally. `backend/settings.py` already reads the
key and `POSTGRES_URL`; without `POSTGRES_URL` digests live in memory. No
Vercel config.

## Scope

In: `vercel.json`, `GET /api/health`, linking the project, the key on
Vercel, a Postgres store connected to the project, one preview deploy. I
run `vercel login` and accept Neon's terms if the CLI asks; you do the rest
with the Vercel CLI.
Out: CI, promote to production (ISSUE-4), new features.

Budget: 120 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Link to a new Vercel project, or to one I name?

## Build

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

- `GET /api/health` → `{"ok": true, "version": "..."}`: the first 7
  characters of `VERCEL_GIT_COMMIT_SHA`, or `dev` when it is not set. It
  must not need the key. Read the variable in `settings.py`.
- Link with `vercel link`; drop any lines it appends to `.gitignore`.
- The key, set by you every time with `--force`, piped from the file so the
  value is on no command line and in no output:

  ```bash
  grep '^OPENROUTER_API_KEY=' backend/.env | cut -d= -f2- \
    | vercel env add OPENROUTER_API_KEY preview,production --sensitive --force
  ```

  Never open, print or `cat` `backend/.env`.
- The database: `vercel integration add neon`, which creates a free Neon
  Postgres, connects it to the project and sets `POSTGRES_URL`. If the
  project already has a store, use it. The first time a Vercel account adds
  Neon, the command stops and prints a link for accepting Neon's terms: give
  me that link, wait until I say I've accepted, then run it again. The app
  creates its table on first use, one per environment.
- Deploy a preview with `vercel deploy --yes < /dev/null` (without a
  terminal it hangs after the upload otherwise). Previews sit behind
  Vercel's login: call them with `vercel curl <path> --deployment <url>`.

## Acceptance checks

- The page checks pass, and `/verify` finds nothing wrong in the app.
- `git ls-files | grep -E '\.env$|\.env\.local|\.vercel'` prints nothing.
- `vercel env ls` lists `OPENROUTER_API_KEY` as `Secret` and `POSTGRES_URL`.
- On the preview: `/api/health` gives `ok: true`; `/api/issues` lists five
  dates; `/api/digest` gives a digest. The same `/api/digest` a second time
  answers in under two seconds (stored).
- Report the preview URL and the changed-line count from `AGENTS.md`.
