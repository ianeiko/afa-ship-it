# ISSUE-1: Skeleton

## Goal

Every box of the app exists and is wired, for one card: the page shows the
first card from the data, each option shows code written in its style, a pick
returns a `ruff.toml` built by the server, and "I don't know" calls the slot
where the agent will go.

## Starting state

`main`: a FastAPI app with no routes (`backend/main.py`), an empty styled
page (`frontend/app/page.tsx`), the UI kit listed in `AGENTS.md`, and the
data in `backend/data/`. Read `backend/data/README.md` for what a card holds.

## Scope

In: three API routes, the `/api` forwarding, one card on the page.
Out: the other cards, going back, settings such as `line-length`, tests,
lint config, a model. Later issues add them.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Before the first pick, which option's code does the card show: the
   recommended option's, or both side by side?
2. Before the first pick, does the config panel show the server's config for
   no picks, or a note saying "pick an option"?

## Build

API, in `backend/` (all JSON). Build the app in a function,
`create_app()`, that defines the routes, and keep `app = create_app()` at
module level for uvicorn: later issues pass things into `create_app`.

| Route | In | Out |
|---|---|---|
| `GET /api/cards` | | `{"cards": [...]}`, the cards from `cards.json` in order |
| `POST /api/config` | `{"picks": {"<card id>": "<option id>"}}` | `{"config": "<ruff.toml text>"}` |
| `POST /api/explain` | `{"cardId": "...", "question": "..."}` (question optional) | `{"explanation": "...", "rules": ["..."]}` |

- The config builder handles an option's `extendSelect` and `ignore` lists,
  written under `[lint]`. Leave `settings` for ISSUE-3. No picks gives a
  valid, near-empty config.
- `/api/explain` calls `explain(card, question)` in `backend/agent.py`. For
  now it returns the card's own `reason` and its `rules`. A model replaces
  its body in ISSUE-4, so the page calls it only when the learner presses
  "I don't know", never on load or on every pick.
- An unknown card id gets a 404.

Page, in `frontend/`, built from the UI kit in `AGENTS.md`:

- `next.config.ts` forwards `/api/*` to `http://127.0.0.1:8000/api/*`. The
  page calls relative `/api/...` URLs only.
- Left, in a `Card`: the first card's question, its two options as
  `Button`s with the recommended one marked, the recommended option's
  `reason`, and the code of the option being looked at in a `CodeBlock`
  (Python). Picking an option shows its code and calls `POST /api/config`.
- An "I don't know" `Button` on the card, drawn as a button
  (`variant="outline"`, never `ghost` or `link`, which read as plain text),
  shows the explanation and the rule codes it names.
- Right: the config text from the server in a `CodeBlock` (TOML). Long lines
  wrap inside the panel instead of running past its edge.

## Acceptance checks

With both servers running (see `AGENTS.md`):

```bash
curl -s localhost:8000/api/cards | python3 -c "import json,sys; print(json.load(sys.stdin)['cards'][0]['question'])"
curl -s -X POST localhost:8000/api/config -H 'content-type: application/json' -d '{"picks":{"imports":"b"}}'
#   the config ignores I001
curl -s -X POST localhost:8000/api/explain -H 'content-type: application/json' -d '{"cardId":"imports"}'
#   the card's reason and ["I001"]
curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:8000/api/explain -H 'content-type: application/json' -d '{"cardId":"nope"}'
#   404
curl -s localhost:3000/api/cards | head -c 80; echo
#   the same cards, through the page's server
```

- Open http://localhost:3000: the first card shows; picking each option
  changes both the code on the card and the config on the right; "I don't
  know" looks like a button and shows the reason.
- `grep -rn "extend-select\|ignore =" frontend/app` prints nothing: the page
  never builds a config.
- Report the changed-line count from `AGENTS.md`.
