# ISSUE-4: Pipeline

## Goal

The same checks run at three moments: the hook on each edit, the static
checks before "done" (the first step of `/pr`), and CI before a merge. Production changes only by promoting
a checked deploy, and is undone by rolling back.

## Starting state

`step-3`: the app is deployed as a preview from the CLI. The static checks
(Ruff, pytest, ESLint, `tsc`) pass without any key. Nothing runs on GitHub.

## Scope

In: one GitHub Actions workflow, a preview per pull request, promote and
roll back through the Vercel CLI.
Out: anything that calls the model in CI, new features.

Budget: 120 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Which GitHub repo should Vercel connect to?

## Build

- `.github/workflows/ci.yml`: on every pull request and push. Two jobs that
  run exactly the static checks that `/pr` runs: `backend/` with `uv`,
  `frontend/` with Node 22 and `npm ci`. No secrets. Say at the top why
  anything that calls the model stays out.
- A preview per pull request: connect the repo with
  `vercel git connect <url> --yes < /dev/null`. Its `main` would become the
  production branch, so first make Vercel skip Git builds of `main`:

  ```bash
  vercel api /v9/projects/<project> -X PATCH \
    -F 'commandForIgnoringBuildStep=[ "$VERCEL_GIT_COMMIT_REF" = "main" ]' < /dev/null
  ```

- Promote and roll back, recording what each command printed and what
  `/api/health` on the production URL said after it:
  1. `vercel promote <preview url> --yes`
  2. `vercel rollback <previous production deploy> --yes`
  3. `vercel promote <preview url> --yes` again

  Two things are not known until you run them: whether promoting builds a
  new deploy, and what a rollback does to the next production deploy. Find
  out and write down what you saw.

## Acceptance checks

- The page checks pass, and `/verify` finds nothing wrong in the app;
  `ci.yml` runs the same static checks as `/pr` and uses no secrets.
- A pushed branch shows a green CI run (`gh run view`) and a Git preview
  whose `/api/health` names the pushed commit.
- The three promote and rollback steps, each with its health output.
- Production serves the digest at the end.
- Report the changed-line count from `AGENTS.md`.
