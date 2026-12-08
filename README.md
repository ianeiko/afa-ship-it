# Ship it: from a prototype to a live app on Vercel

Claude writes the code. You set the rules, review every diff and decide what
ships.

The app is a **TLDR AI digest**: one page that opens on a short digest of the
latest [TLDR AI](https://tldr.tech/ai) issue, with a button for each of the
last five issues. It started as a Claude skill; here it is a small LangChain
app anyone can open with a URL.

```
page (Next.js) ─ /api ─▶ FastAPI ─▶ stored digest? ─ yes ─▶ return it
                                        └─ no ─▶ the agent ─▶ tldr.tech ─▶ store it
```

The model runs once per issue. Every visitor after the first reads the stored
digest, from Postgres when `POSTGRES_URL` is set and from memory when it
isn't.

**The look is preloaded.** The page already uses the shadcn preset
`b1ZOzzls8` (Twitter) and Noto Sans. No step changes colours or fonts, so
each PR's diff shows only that step's change.

## Setup

You need [Claude Code](https://code.claude.com/docs/en/setup),
[git](https://git-scm.com/downloads),
[Node 22 or newer](https://nodejs.org/en/download),
[uv](https://docs.astral.sh/uv/getting-started/installation/), an
[OpenRouter](https://openrouter.ai/keys) key in `backend/.env` as
`OPENROUTER_API_KEY=...`, and from step 1 on [jq](https://jqlang.org/download/)
(the lint hook reads its input with it). Step 3 needs a free
[Vercel](https://vercel.com) account and the Vercel CLI (`npm i -g vercel`,
then `vercel login`: that login is the only Vercel step you do by hand;
Claude does the rest, keys and database included); step 4 your own copy of
this repo on GitHub; step 5 a free [LangSmith](https://smith.langchain.com)
API key.

```bash
cd backend && uv sync && cd ..
cd frontend && npm install && cd ..
```

## Run

```bash
cd backend && uv run uvicorn main:app --reload --port 8000   # terminal 1
cd frontend && npm run dev                                    # terminal 2
cd backend && uv run pytest -q                                # tests: no key, no network
```

Open http://localhost:3000. The first visit to an issue waits a few seconds
for the model; later visits read the stored digest.

## The steps

The start branch is a working prototype with its tests. Every step after it
is a workflow PR: none of them builds the app's logic.

| Step | Brief | What it asks for |
|---|---|---|
| 1 Kit | [ISSUE-1.md](./ISSUE-1.md) | a lint hook, `/verify`, Playwright MCP, a skill that opens a PR with a review guide |
| 2 Feature | [ISSUE-2.md](./ISSUE-2.md) | a dark mode toggle (the preset already has dark colours), checked in a browser, screenshots in the PR |
| 3 Live | [ISSUE-3.md](./ISSUE-3.md) | `vercel.json`, the key, the database, a preview deploy, all through the Vercel CLI |
| 4 Pipeline | [ISSUE-4.md](./ISSUE-4.md) | CI, a preview per PR, promote and roll back |
| 5 Traces | [ISSUE-5.md](./ISSUE-5.md) | LangSmith, one project per environment |
| 6 Improve | [ISSUE-6.md](./ISSUE-6.md) | a skill that turns a bad trace into a scored prompt fix |
| Optional | [ISSUE-10.md](./ISSUE-10.md) | sign-in with Clerk (not run) |

The steps have not been run for this app yet, so there are no step branches
or PRs to compare with.

To run a step yourself, branch from the step before it, start `claude`, paste
this prompt and add your answers to the brief's "ask me first" questions:

> Read ISSUE-n.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.
