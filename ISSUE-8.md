# ISSUE-8: Pipeline

## Goal

The same checks run at three moments: the hook on each edit, `/verify`
before you say "done", and CI before a merge. Production then changes only
by promoting a deploy that was checked, and is undone by rolling back.

## Starting state

`step-7`: the app is live on Vercel, deployed from the CLI. The static
checks in step 1 of `.claude/skills/verify/SKILL.md` pass without any key
(the tests use a scripted model). Nothing runs on GitHub.

## Scope

In: one GitHub Actions workflow, a preview per pull request, promote and
roll back through the Vercel CLI.
Out: evals in CI, new app features, a named staging environment.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Which GitHub repo should Vercel connect to (`https://github.com/<owner>/<repo>`)?

## Build

- If this folder has no `.vercel/`, link it to the existing project first
  (`vercel link --yes --project <project>`); drop any lines it appends to
  `.gitignore`.
- `.github/workflows/ci.yml`: on every `pull_request` (no branch filter:
  the PRs are stacked, each based on the step before) and on pushes to
  `main`. Two jobs that run exactly the commands in step 1 of
  `.claude/skills/verify/SKILL.md`: one for `backend/` with `uv` (versions
  from `backend/.python-version` and `pyproject.toml`), one for `frontend/`
  with Node 22 and `npm ci`. No secrets: nothing in these checks needs a
  key. The evals stay out of CI because they need a key and cost money on
  every push; they run on demand. Say so in a comment at the top of the
  file.
- A preview per pull request. Connecting the repo makes its `main` the
  production branch, and `main` here is the start state (a page with only
  its title): the next push to `main` would replace the live app. So first
  tell Vercel to skip every Git build of `main`, then connect:

  ```bash
  vercel api /v9/projects/<project> -X PATCH \
    -F 'commandForIgnoringBuildStep=[ "$VERCEL_GIT_COMMIT_REF" = "main" ]' < /dev/null
  vercel git connect <repo url> --yes < /dev/null
  ```

  The command exits 0 (skip) for `main` and 1 (build) for any other branch.
  Production then changes only from the CLI.
- Promote and roll back, through the CLI. Do these in order and record
  what each command printed and what `/api/health` said after it:
  1. `vercel deploy --yes < /dev/null`: a preview of this branch.
  2. Check it: `vercel curl /api/health --deployment <url>` and one
     `POST /api/config`.
  3. `vercel promote <url> --yes`, then `curl` the production URL's
     `/api/health`. Does it serve the preview now? Did promoting rebuild
     it (`vercel inspect`, `vercel ls`)?
  4. `vercel rollback <the previous production deploy> --yes` (with no
     deploy named it only reports status; `vercel ls --prod` lists them),
     then health again: which deploy is live?
  5. `vercel promote <url> --yes` again, then health.

  Two things are not known until you run them: whether promoting a preview
  rebuilds it, and what a rollback does to later production deploys. Find
  out and write down what you saw. `/api/health` says `dev` for a deploy
  made from a folder without a GitHub remote; tell deploys apart by URL
  with `vercel inspect <production domain>`.

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass.
- `ci.yml` runs the same commands as step 1 of the verify skill, no more
  and no fewer, and uses no secrets.
- `vercel api /v9/projects/<project> < /dev/null` shows the ignore command,
  and `vercel git connect` reported the repo as connected.
- The five promote and rollback steps, each with its health output.
- Production serves the promoted preview at the end.
- Report the changed-line count from `AGENTS.md`.
