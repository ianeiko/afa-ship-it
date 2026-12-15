# Your LangChain agent, live on Vercel

The app is a one-page digest of the [TLDR AI](https://tldr.tech/ai)
newsletter. It opens on the latest issue and has a button for each of the
last five. A LangChain agent writes each issue's digest once. The app stores
it in Postgres (in memory without `POSTGRES_URL`), and later visitors read
the stored copy. In the workshop, Claude writes the code and you review every
diff.

The look is preloaded (shadcn preset `b1ZOzzls8`, Twitter), so no step
changes colours or fonts.

## Setup

You need [Claude Code](https://code.claude.com/docs/en/setup),
[Node 22 or newer](https://nodejs.org/en/download),
[uv](https://docs.astral.sh/uv/getting-started/installation/) and an
[OpenRouter](https://openrouter.ai/keys) key. Put the key in `backend/.env`
as `OPENROUTER_API_KEY=...`.

```bash
cd backend && uv sync && cd ..
cd frontend && npm install && cd ..
```

Later steps need more:

- step 1: [jq](https://jqlang.org/download/), which the lint hook uses, and
  Playwright's browser for the page checks
  (`cd frontend && npx playwright install chromium`)
- step 3: a free [Vercel](https://vercel.com) account and the CLI
  (`npm i -g vercel`). You run `vercel login`, and the first time your
  account adds Neon you accept its terms in the browser. Claude does the rest.
- step 4: your own copy of this repo on GitHub
- step 5: a free [LangSmith](https://smith.langchain.com) API key

## Run

```bash
cd backend && uv run uvicorn main:app --reload --port 8000   # terminal 1
cd frontend && npm run dev                                    # terminal 2
cd backend && uv run pytest -q                                # tests, no key needed
```

Open http://localhost:3000. The first visit to an issue waits a few seconds
for the model.

Locally, leave `POSTGRES_URL` out of `backend/.env`: digests are then kept
in the API process's memory. A restart forgets them, and `--reload` restarts
on every code change, so the next visit calls the model again. The database
arrives in step 3, on Vercel.

## Steps

`main` is the working prototype. Each step is one brief and one PR, and none
of them builds the app's logic.

| Step | Brief | What it adds |
|---|---|---|
| 1 Kit | [ISSUE-1.md](./ISSUE-1.md) | a lint hook, page checks, Playwright MCP, a launch recipe shared by `/run` and the project `/verify`, a PR review guide built from the report |
| 2 Feature | [ISSUE-2.md](./ISSUE-2.md) | a dark mode toggle, with screenshots in the PR |
| 3 Live | [ISSUE-3.md](./ISSUE-3.md) | a preview deploy, the key and the database, all through the Vercel CLI |
| 4 Pipeline | [ISSUE-4.md](./ISSUE-4.md) | CI, a preview per PR, promote and roll back |
| 5 Traces | [ISSUE-5.md](./ISSUE-5.md) | LangSmith, one project per environment |
| 6 Improve | [ISSUE-6.md](./ISSUE-6.md) | a skill that turns a bad trace into a scored prompt fix |
| Optional | [ISSUE-10.md](./ISSUE-10.md) | sign-in with Clerk |

Start step 1 from `main`. Build and test the offline helper and Playwright
MCP before generating the launch recipe. Branch each later step from your
own previous step to keep the kit.

When you're ready for review, use `/pr`. It runs the checks and opens a
draft PR with a review guide and screenshots. For the same checks without
a PR, run `/verify` on demand. This project skill overrides Claude Code's
bundled command. For a quick look at the offline app, use `/run`.

Compare your work with the `step-n` branches and their draft PRs (#10
through #15). The original PR descriptions refer to the earlier bundled
`/verify`. Follow the project skill in each step branch for current checks.

For each step, start `claude` and paste:

> Read ISSUE-n.md and implement it end to end. My answers to its "ask me
> first" questions: (write them here). Run its acceptance checks and fix
> failures within scope. Then report the changed-line count from AGENTS.md.
