# ISSUE-5: Assist

## Goal

The model helps before and after the cards. Before: describe your project in
a sentence or two and the model suggests a pick for every card, each with a
one-line reason; the cards mark the suggestion, and you still click. After:
the model writes a short "why these rules" summary of your picks beside the
`ruff.toml`. Both answers are structured data, not free text the page has to
parse.

## Starting state

`step-4`: the deck, the config and "I don't know" with two tools work.
`chat_model()` in `backend/agent.py` builds the model.

## Scope

In: two routes, two seams for tests, a start panel and a summary on the page.
Out: deploys (ISSUE-6), a guardrail and tests around the model (ISSUE-7).
The model never writes or changes the config: the server still builds it
from picks.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. When the model's suggestion differs from the recommended option, does
   the card show both marks, or only the suggestion?
2. The summary: written automatically after the last card, or on an
   "Explain my config" button?

## Build

- `chat_model()` takes an optional `max_tokens`, so each use sets its own.
- Suggestions, in `backend/assist.py`:
  - `build_suggester(model=None)` returns `suggest(description) -> list`
    of `{"cardId", "option", "why"}`, one per card. It calls the model with
    `with_structured_output` and a Pydantic schema. The prompt lists every
    card compactly: id, question, the two option labels, the recommended
    option, and `usedBy`. Drop any item whose `cardId` or `option` is not in
    `cards.json`. `max_tokens` 3000.
  - `POST /api/suggest`: `{"description": "..."}` in (at most 1000
    characters, else 422 before any model call), `{"suggestions": [...]}`
    out.
- Summary, in the same file:
  - `build_summarizer(model=None)` returns
    `summarize(picks, config) -> str`: four to six plain sentences on what
    the config enforces and why, from the picks and the config text. The
    prompt gives each pick's card question, chosen label and the card's
    `reason`, and says the config lists only changes from Ruff's default, so
    a rule with no line in it may still be on. `max_tokens` 2000: this model
    reasons before it writes, and the reasoning counts against the cap (at
    500 it used 434 on reasoning and the summary stopped mid-sentence).
  - `POST /api/summary`: `{"picks": {...}}` in (only known card and option
    ids, else 422), `{"summary": "..."}` out. The server builds the config
    text from the picks itself.
- `create_app(explainer=None, suggester=None, summarizer=None)`: each is
  used if given, else built on first use. Without a key, the two new routes
  answer 503 like `/api/explain`.
- Page: before the first card, a start panel: a `Textarea` ("Describe your
  project"), "Suggest picks" and "Skip" `Button`s, a `Loader` while waiting.
  Each card then marks the suggested option with a `Badge` and shows its
  `why`. The summary, per "ask me first", shows beside the config
  (`MessageResponse`).

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass.
- With the key in `backend/.env`:

  ```bash
  curl -s -X POST localhost:8000/api/suggest -H 'content-type: application/json' \
    -d '{"description":"A FastAPI service with pytest tests. We log with logging and never use print."}' \
    | python3 -c "import json,sys; s=json.load(sys.stdin)['suggestions']; print(len(s)); print([x for x in s if x['cardId']=='print'])"
  #   34, and the print card suggests flagging print
  curl -s -X POST localhost:8000/api/summary -H 'content-type: application/json' -d '{"picks":{"imports":"a","print":"b"}}'
  #   a few sentences that mention sorted imports and print
  python3 -c "import json; d=json.load(open('backend/data/cards.json')); print(json.dumps({'picks': {c['id']: c['recommended'] for c in d['cards']}}))" > /tmp/all.json
  curl -s -X POST localhost:8000/api/summary -H 'content-type: application/json' -d @/tmp/all.json
  #   four to six sentences for all 34 picks, ending with a full sentence
  python3 -c "import json; print(json.dumps({'description':'x'*1001}))" > /tmp/long.json
  curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:8000/api/suggest -H 'content-type: application/json' -d @/tmp/long.json
  #   422
  ```

- In the page: describe a project, press "Suggest picks": the cards show
  the suggestions; you still click each. At the end, the summary shows
  beside the config.
- Report the changed-line count from `AGENTS.md`.
