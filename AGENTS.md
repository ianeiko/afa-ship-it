# TLDR AI digest

One page that shows a short digest of the TLDR AI newsletter. It opens on
the latest issue and has a button for each of the last five issues. An agent
with three tools writes each issue's digest once, and the app stores it so
every visitor after the first reads the stored copy. `STACK.md` names the
stack and why.

## Layout

- `backend/`: FastAPI on Python 3.13, run with `uv`.
  - `main.py`: the routes, `GET /api/issues` and `GET /api/digest?date=`.
  - `digest.py`: the agent (`create_agent`) and its tools `today`,
    `list_issues`, `fetch_issue`.
  - `prompts/digest.md`: the system prompt. A prompt change is a change to
    this file only.
  - `tldr.py`: reads tldr.tech (`Live`) or saved issues (`Saved`).
  - `store.py`: stored digests, in Postgres when `POSTGRES_URL` is set and
    in memory otherwise.
  - `settings.py`: the only code that reads the environment.
  - `checks.py`: code checks on a digest. `evals.py`: freezes a traced run
    into the LangSmith dataset `afa-ship-it-digest-frozen` and scores the
    prompt on it (real model, costs money).
  - `tests/`: saved issues, a scripted model and a fixed day. No key, no
    network.
- `frontend/`: Next.js 16, React 19, Tailwind 4. Read `frontend/AGENTS.md`
  before writing Next.js code: this version differs from older ones.
- `ISSUE-n.md`: one brief per step.

## Look and UI kit

The look is set already: the shadcn preset `b1ZOzzls8` (Twitter) in
`frontend/app/globals.css` and Noto Sans in `frontend/app/layout.tsx`. Keep
it. Don't change colours, radius or font in a step, so every diff shows only
the step's own change.

Build from the generated components in `frontend/components/ui/` (`Button`,
`Card` and its parts, `Badge`, `ButtonGroup`, `Collapsible`, `ScrollArea`,
`Separator`, `Tooltip`). Don't edit them; add one with
`npx shadcn@latest add <name>`. The digest is Markdown, rendered by
`react-markdown` inside `.digest`.

## Rules

- The server picks the issue date. The page never sends free text to the
  model.
- A digest is stored only if the agent fetched that day's issue. Never store
  an error.
- Keys live in `backend/.env`, which git ignores. Refer to a key by its
  variable name; never print its value, and never open `backend/.env`.
- Vercel goes through the Vercel CLI. I run `vercel login` and accept a
  Marketplace integration's terms in the browser when the CLI asks; you do
  the rest, keys included: pipe a value from `backend/.env` into
  `vercel env add NAME ... --sensitive --force`, never type it on a command
  line.
- Traces go to LangSmith when `LANGSMITH_TRACING=true` and
  `LANGSMITH_API_KEY` are set, one project per environment
  (`LANGSMITH_PROJECT`): `afa-ship-it-local`, `afa-ship-it-preview`,
  `afa-ship-it-production`. A trace holds the request and the digest;
  anyone in the LangSmith workspace can read it. Tests send none.
- Stay inside the issue's scope. If the issue says "ask me first" and the
  prompt did not answer, stop and ask.

## Size

Each issue has a budget of changed lines. Finish the issue, then report the
number from this command and, if it is over the budget, what pushed it over:

```bash
git add -N . && git diff --numstat HEAD -- . \
  ':!backend/uv.lock' ':!frontend/package-lock.json' ':!backend/tests/issues' \
  | awk '{n += $1 + $2} END {print n}'
```

## Run

```bash
cd backend && uv run uvicorn main:app --reload --port 8000   # API
cd frontend && npm run dev                                    # page on :3000
cd backend && uv run pytest -q                                # tests, no key
```

## Check

```bash
cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest -q
cd frontend && npm run lint && npm run typecheck
scripts/servers.sh up        # offline API + page on free ports; prints PAGE_URL
cd frontend && PAGE_URL=<page> npm run check   # page checks (Playwright)
scripts/servers.sh trace     # requests and tool calls; `down` stops them
```

- `.claude/hooks/lint.sh` lints each file Claude writes (Ruff, ESLint).
- `/run` and `/verify` launch the app through `run-tldr-digest`
  (`.claude/skills/`), offline, and drive it with Playwright MCP
  (`.mcp.json`). There is no project `/verify`: never write
  `.claude/skills/verify/`.
- `/pr` opens a draft PR with a review guide and screenshots.
- `/improve-from-trace <run URL>` turns a bad LangSmith run into a scored
  prompt fix (`backend/evals.py`, real model, costs money).
