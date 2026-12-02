# Ship it: from a working prototype to a live app

You start with a prototype that works on your laptop: a chat app that answers
staff questions from a company handbook. You finish with the same app live on
Vercel, with tests, guardrails, evals, a real database and a checklist for the
day after launch. Claude Code writes the code. You make the product decisions
and check the results.

```
browser ─ useChat ─▶ Next.js page ─ /api ─▶ FastAPI ─▶ LangChain agent ─▶ OpenRouter
                                              │            └─ search_handbook ─▶ vectors
                                              └─ conversation memory
prototype: vectors and memory live in the Python process
live:      both live in Postgres (Supabase), the app runs on Vercel
```

## Setup

You need four tools:
[Claude Code](https://code.claude.com/docs/en/setup),
[git](https://git-scm.com/downloads),
[Node 22 or newer](https://nodejs.org/en/download) and
[uv](https://docs.astral.sh/uv/getting-started/installation/).
This exercise adds an [OpenRouter](https://openrouter.ai/keys) key now, and
free [Vercel](https://vercel.com) and [LangSmith](https://smith.langchain.com)
accounts later (ISSUE-3 and ISSUE-4). The database is Supabase, added from
inside Vercel in ISSUE-3.

```bash
cp backend/.env.example backend/.env     # then put your key in OPENROUTER_API_KEY
npx skills add langchain-ai/langchain-skills --skill langchain-build-agent --skill langchain-agent-tracing --yes
npx skills add confident-ai/deepeval --skill deepeval --yes
bash scripts/check.sh                    # MISSING = fix now, todo = an issue does it
```

The two `npx skills` lines give Claude Code current LangChain and DeepEval
guidance. They add `.agents/`, `.claude/` and `skills-lock.json`; commit them. For any other library, paste current docs from
[Context7](https://context7.com) above your prompt.

Or open `claude` here and paste:

> Set this machine up for this repo. Run `bash scripts/check.sh` and fix every MISSING line until none are left. Install dependencies and the agent skills from the README yourself. I paste my OpenRouter key into `backend/.env` myself; never print it. Leave `todo` lines alone.

## Run

```bash
cd backend && uv run uvicorn main:app --reload     # terminal 1
cd frontend && npm run dev                         # terminal 2
python3 scripts/smoke.py                           # terminal 3
```

Open http://localhost:3000 and ask "What is the home office budget?".
The smoke check prints several FAIL lines. Each names the issue that fixes it.

## The four steps

Start `claude` in this folder and paste one prompt at a time. Finish each
issue's acceptance checks before the next.

**1. [ISSUE-1.md](./ISSUE-1.md): tests that need no key.**

> Read @ISSUE-1.md and implement it end to end. Ask me its questions before writing code. Run the acceptance checks yourself and fix failures within scope. Then show me what you verified and which tests failed before your fix.

**2. [ISSUE-2.md](./ISSUE-2.md): guardrails and evals.**

> Read @ISSUE-2.md and implement it end to end. Ask me for the attack phrases, the honest lookalikes and my score prediction before writing code. Run the acceptance checks, record the eval scores as observed, and tell me what to try in the browser.

**3. [ISSUE-3.md](./ISSUE-3.md): secrets, Postgres and the deploy.**

> Read @ISSUE-3.md and implement it. Check the Vercel and Supabase commands against current docs before running them. Stop whenever you need my login, a browser step or a secret, and tell me exactly what to do. Never print a secret. Run the smoke check against `vercel dev --local` first, ask me before the production deploy, and run the smoke check against the public URL after it.

**4. [ISSUE-4.md](./ISSUE-4.md): after launch.**

> Read @ISSUE-4.md and implement it. Then run the smoke check against the live URL, show me the trace and the log line for that request, and fill in the launch checklist with the numbers you measured.

You are done when `python3 scripts/smoke.py https://<your-app>.vercel.app`
prints `all checks passed`.

Stuck, or curious how we did it? The `solution` branch holds the finished
app: `git diff main solution -- backend/helpdesk/agent.py`.

## Troubleshooting

| What you see | Fix |
| --- | --- |
| `KeyError: 'OPENROUTER_API_KEY'` on start | `backend/.env` is missing or empty. See Setup. |
| The page says the helpdesk could not answer | Is the back end running on port 8000? Read its terminal. |
| The answer appears all at once, after a pause | Expected: `openai/gpt-6-luna` thinks, then sends its answer in one burst. The smoke check usually prints a `warn` line about it. ISSUE-4 shortens the pause. |
| 401 from OpenRouter | The key is wrong or out of credit: https://openrouter.ai/keys |
