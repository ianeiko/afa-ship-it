# ISSUE-4: The agent

## Goal

"I don't know" gets a real explanation. A model explains the card in plain
words, using one tool that looks up Ruff's own text for a rule, and says
which rules it looked up. Under the explanation, a box takes follow-up
questions. The model may recommend an option; only the learner picks.

## Starting state

`step-3`: the whole deck works. `explain(card, question)` in
`backend/agent.py` returns the card's own reason. No model, no key.

## Scope

In: the agent, its tool, the limits, the follow-up box, a seam for tests.
Out: deploys, a settings module (ISSUE-5), tests around the agent and a
guardrail (ISSUE-6). The config builder does not change: the model never
touches the config.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. May the explanation end with the option the model would pick, or only
   explain both?
2. Cap on the answer's length: 300 or 600 tokens?

## Build

- `uv add "langchain[openai]" python-dotenv` in `backend/`.
- The key: `OPENROUTER_API_KEY` in `backend/.env` (git ignores it; I put it
  there myself). The model: `OPENROUTER_MODEL`, default `openai/gpt-6-luna`.
  Load `.env` with `python-dotenv`. Never print or log the key.
- The model: LangChain's `ChatOpenAI` pointed at OpenRouter
  (`base_url="https://openrouter.ai/api/v1"`), `temperature=0`, `max_tokens`
  from "ask me first", and `extra_body={"reasoning": {"effort": "low"}}`
  (this model thinks first; low effort halves the wait).
- The agent: `langchain.agents.create_agent` with one tool,
  `lookup_rule(code)`, which returns that rule's `name`, `summary` and, if
  present, `explanation` from `backend/data/rules.json`, or says the code is
  unknown. The system prompt gives the card (question, options, example,
  recommended option and reason) and tells the model to look up the card's
  example rules before it answers, and to write plain text.
- `explain(card, question, history)` returns
  `{"explanation": ..., "rules": [...]}`, where `rules` are the codes the
  tool was actually called with, taken from the agent's tool messages, not
  from the model's text.
- `backend/main.py` gets `create_app(agent=None)`: it builds the app and
  uses the given agent, or builds the real one on first use. Keep
  `app = create_app()` at module level for uvicorn. Without a key,
  `/api/explain` answers 503 with a message naming `OPENROUTER_API_KEY`;
  the other routes work.
- Limits, checked before any model call (a refused request makes no model
  call): `question` at most 500 characters, `history` at most 6 turns of
  `{"role": "user" | "assistant", "content": str}`. Over the limit: 422.
- Page: "I don't know" shows the explanation and the rule codes; under it a
  text box and "Ask" send a follow-up with the turns so far. Show "Thinking…"
  while waiting. Clear the thread when the card changes.

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass.
- With the key in `backend/.env`:

  ```bash
  curl -s -X POST localhost:8000/api/explain -H 'content-type: application/json' -d '{"cardId":"print"}'
  #   an explanation, and "rules" includes T201
  curl -s -X POST localhost:8000/api/explain -H 'content-type: application/json' \
    -d '{"cardId":"print","question":"Is logging really better for a CLI?","history":[{"role":"assistant","content":"T201 flags print."}]}'
  python3 -c "import json; print(json.dumps({'cardId':'print','question':'x'*501}))" \
    | curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:8000/api/explain -H 'content-type: application/json' -d @-
  #   422
  ```

- With `backend/.env` moved away and the API restarted: `/api/explain`
  answers 503 naming `OPENROUTER_API_KEY`; `/api/config` still works.
- In the page: "I don't know" on a card shows an explanation and its rule
  codes; a follow-up question gets an answer.
- Report the changed-line count from `AGENTS.md`.
