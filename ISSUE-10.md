# ISSUE-10: Sign-in (optional)

**This brief has no reference PR and was not run.** Steps 1 to 9 each have
a branch and a PR made by their prompt; this one has neither. The only
thing run for it: `vercel integration discover clerk` lists Clerk
(2026-12-07). Expect to fix things as you go, and check every command
against Clerk's and Vercel's current docs.

## Goal

The three model routes need a signed-in user; building a config stays open
to everyone. A stranger who finds the URL can still pick cards and copy a
config, but can't spend your model credit.

## Starting state

`step-9`: the app is live, traced and checked in CI. Anyone can call
`/api/explain`, `/api/suggest` and `/api/summary`.

## Scope

In: Clerk installed through the Vercel CLI, sign-in on the page, the three
model routes checking the session.
Out: user accounts in a database, saved picks, roles, per-user limits.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Which sign-in methods: email codes only, or also Google or GitHub?
2. A signed-out click on "I don't know": a sign-in prompt in place, or a
   redirect to a sign-in page?

## Build

- Install Clerk on the Vercel project with `vercel integration add clerk`.
  It may need my browser for terms or the account link: if it stops for
  that, tell me what to click and wait. It should add Clerk's keys to the
  project; pull the publishable key into `frontend/.env.local` and the
  secret key into `backend/.env` the same way ISSUE-6 handles keys: by
  name, never printed.
- Page: Clerk's Next.js package. "Build a config" works signed out; the
  model buttons ask the user to sign in first.
- API: `backend/settings.py` gains Clerk's secret key; a dependency on the
  three model routes verifies the session token the page sends and answers
  401 without one. `/api/cards`, `/api/config` and `/api/health` stay open.
- Tests: a request with no token gets 401 on each model route and makes no
  model call (the scripted model from ISSUE-7 counts calls); the open
  routes still answer.

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass with no Clerk
  key in the environment.
- Signed out, on a preview: `/api/config` answers; `POST /api/explain`
  answers 401.
- Signed in on the page: "I don't know" explains a card.
- `vercel env ls` lists Clerk's keys; no Clerk key is in git.
- Report the changed-line count from `AGENTS.md`.
