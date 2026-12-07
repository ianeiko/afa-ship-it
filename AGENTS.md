# Lint Picker

One page that turns 34 this-or-that decisions into a ready `ruff.toml`. A
model helps: it explains a card, answers follow-ups and suggests picks. Only
the learner picks. `STACK.md` names the stack and why.

## Layout

- `backend/`: FastAPI on Python 3.13, run with `uv`. `main.py` holds the app.
- `backend/data/`: `cards.json` (the decisions), `projects.json` (which
  popular projects turn which rules on), `rules.json` (Ruff's own rule text).
  `backend/data/README.md` explains every field. Never edit `rules.json` by
  hand.
- `frontend/`: Next.js 16, React 19, Tailwind 4. Read `frontend/AGENTS.md`
  before writing Next.js code: this version differs from older ones.
- `ISSUE-n.md`: one brief per step.

## UI kit (already installed in `frontend/components/`)

Build the page from these; don't hand-style what they already do, and don't
edit the files (they are generated: `npx shadcn@latest add ...`).

- shadcn/ui: `Button`, `Card` (`CardHeader`, `CardTitle`, `CardDescription`,
  `CardContent`, `CardFooter`), `Badge`, `Textarea`, `Separator`,
  `ScrollArea`, `Tooltip`.
- AI Elements: `CodeBlock` (Shiki-highlighted; it highlights once, so give it
  `key={code}` when the code can change), `CodeBlockCopyButton`, `Message`
  and `MessageContent` (one turn of a conversation), `MessageResponse`
  (renders the model's Markdown), `Suggestion` and `Suggestions` (clickable
  chips), `Loader`, `Sources` (`SourcesTrigger`, `SourcesContent`, `Source`).

## Rules

- The server builds the config. The page sends picks and shows the text it
  gets back; it never builds or edits a config itself.
- The page reads every card's text from the API, never from a copy in the
  frontend.
- The model may explain, suggest and summarise. It never writes or changes
  the config.
- Keys live in `backend/.env`, which git ignores. Refer to a key by its
  variable name; never print its value, and never open `backend/.env`.
- Vercel goes through the Vercel CLI. I run `vercel login`; you do the rest,
  keys included: pipe a value from `backend/.env` into
  `vercel env add NAME ... --sensitive --force`, never type it on a command
  line.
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
