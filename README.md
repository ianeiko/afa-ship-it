# Ship it: one live app in nine small PRs

Claude writes the code. You pick the stack, set the rules and review every
diff.

The app is **Lint Picker**: one page that turns 34 this-or-that decisions
into a ready `ruff.toml` for your Python project. Each card shows the code
each choice leads to and how many of 26 popular projects (FastAPI, Pydantic,
pandas, Ruff itself...) make it. A model explains any card you are unsure
about, suggests picks from a description of your project, and sums up your
config. Only you pick.

```
page (Next.js) ─ /api ─▶ FastAPI ─▶ builds ruff.toml from your picks
                            └─ the agent ─▶ Ruff's rule text, who uses each rule
```

## Setup

You need [Claude Code](https://code.claude.com/docs/en/setup),
[git](https://git-scm.com/downloads),
[Node 22 or newer](https://nodejs.org/en/download),
[uv](https://docs.astral.sh/uv/getting-started/installation/) and, from
step 2 on, [jq](https://jqlang.org/download/) (the lint hook reads its input
with it). Step 4 needs an [OpenRouter](https://openrouter.ai/keys) key; step
6 a free [Vercel](https://vercel.com) account and the Vercel CLI
(`npm i -g vercel`, then `vercel login`: that login is the only Vercel step
you do by hand; Claude does the rest, keys included); step 8 your own copy
of this repo on GitHub; step 9 a free [LangSmith](https://smith.langchain.com)
API key.

```bash
cd backend && uv sync && cd ..
cd frontend && npm install && cd ..
```

## Run

```bash
cd backend && uv run uvicorn main:app --reload --port 8000   # terminal 1
cd frontend && npm run dev                                    # terminal 2
```

Open http://localhost:3000. On `main` the page has only its title: the steps
build it.

## The nine steps

Each step is a brief (`ISSUE-n.md`), a branch (`step-n`) and a pull request
that shows the diff the prompt below produced. Read the PR before you run
the step yourself: exploring the diff is the point.

To run a step yourself, branch from the step before it, start `claude`, paste
the prompt and add your answers to the brief's "ask me first" questions:

```bash
git switch -c my-step-2 origin/step-1     # step 1 starts from origin/main
```

**1. [ISSUE-1.md](./ISSUE-1.md), [PR #6](https://github.com/ianeiko/afa-ship-it/pull/6): the skeleton.** One card, its code per
option, one config, the agent's empty slot.

> Read ISSUE-1.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**2. [ISSUE-2.md](./ISSUE-2.md), [PR #1](https://github.com/ianeiko/afa-ship-it/pull/1): the rules.** Ruff and ESLint config, a hook
that shows Claude its lint failures, and a project `/verify` skill.

> Read ISSUE-2.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**3. [ISSUE-3.md](./ISSUE-3.md), [PR #2](https://github.com/ianeiko/afa-ship-it/pull/2): the cards.** All 34 cards, back and change,
who uses each choice, the full config, tests that run the real Ruff.

> Read ISSUE-3.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**4. [ISSUE-4.md](./ISSUE-4.md), [PR #3](https://github.com/ianeiko/afa-ship-it/pull/3): the agent.** "I don't know" explains a card
from Ruff's rule text and who uses each rule, with follow-up chips. Put your
OpenRouter key in `backend/.env` as `OPENROUTER_API_KEY=...` first.

> Read ISSUE-4.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**5. [ISSUE-5.md](./ISSUE-5.md), [PR #4](https://github.com/ianeiko/afa-ship-it/pull/4): assist.** Describe your project and get a
suggested pick per card; get a summary of your config at the end.

> Read ISSUE-5.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**6. [ISSUE-6.md](./ISSUE-6.md), [PR #5](https://github.com/ianeiko/afa-ship-it/pull/5): live.** One settings module for the key,
`vercel.json`, a health route, one deploy. Claude sets the key on Vercel
through the CLI, piped from `backend/.env`. Needs `vercel login`.

> Read ISSUE-6.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**7. [ISSUE-7.md](./ISSUE-7.md), [PR #7](https://github.com/ianeiko/afa-ship-it/pull/7): checks.** A guardrail before the model,
tests with a scripted model, one eval with a judge model.

> Read ISSUE-7.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**8. [ISSUE-8.md](./ISSUE-8.md), [PR #8](https://github.com/ianeiko/afa-ship-it/pull/8): pipeline.** CI runs the same checks as
`/verify` on every PR; a preview per PR; promote a checked deploy to
production and roll it back, all through the Vercel CLI.

> Read ISSUE-8.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**9. [ISSUE-9.md](./ISSUE-9.md), [PR #9](https://github.com/ianeiko/afa-ship-it/pull/9): traces and an eval loop.** Every model call
traced in LangSmith; a dataset from a failing trace; a judge scores the
summary prompt before and after one fix; a launch checklist. Put your
LangSmith key in `backend/.env` as `LANGSMITH_API_KEY=...` first.

> Read ISSUE-9.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.

**Optional: [ISSUE-10.md](./ISSUE-10.md): sign-in.** Clerk through the
Vercel CLI; the model routes need a signed-in user. No branch, no PR: this
brief was not run.

To see what any step changed:

```bash
git diff origin/step-1 origin/step-2 -- . ':!backend/uv.lock' ':!frontend/package-lock.json'
```
