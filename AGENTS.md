# Lint Picker

One page that turns about twelve this-or-that picks into a ready `ruff.toml`.
`STACK.md` names the stack and why.

## Layout

- `backend/`: FastAPI on Python 3.13, run with `uv`. `main.py` holds the app.
- `backend/data/cards.json`: the decisions. `backend/data/rules.json`: Ruff's
  own rule text, built by `backend/scripts/build_rules.py`. Never edit
  `rules.json` by hand; `backend/data/README.md` says how to rebuild it.
- `frontend/`: Next.js 16, React 19, Tailwind 4. Read `frontend/AGENTS.md`
  before writing Next.js code: this version differs from older ones.
- `ISSUE-n.md`: one brief per step.

## Rules

- The server builds the config. The page sends picks and shows the text it
  gets back; it never builds or edits a config itself.
- The page reads every card's text from the API, never from a copy in the
  frontend.
- The model, once there is one, may explain and recommend. It never writes or
  changes the config.
- Keys live in `backend/.env`, which git ignores. Refer to a key by its
  variable name; never print its value.
- Stay inside the issue's scope. If the issue says "ask me first" and the
  prompt did not answer, stop and ask.

## Size

Each issue has a budget of changed lines. Finish the issue, then report the
number from this command and, if it is over the budget, what pushed it over:

```bash
git add -N . && git diff --numstat HEAD -- . \
  ':!backend/uv.lock' ':!frontend/package-lock.json' ':!backend/data' \
  | awk '{n += $1 + $2} END {print n}'
```

## Run

```bash
cd backend && uv run uvicorn main:app --reload --port 8000   # API
cd frontend && npm run dev                                    # page on :3000
```
