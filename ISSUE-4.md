# ISSUE-4: The agent

## Goal

"I don't know" gets a real explanation. A model explains the card in plain
words with two tools: one looks up Ruff's own text for a rule, one looks up
which of the surveyed projects turn a rule on. It says which rules it looked
up and offers two or three follow-up questions as chips; a box takes your
own. The model may recommend an option; only the learner picks.

## Starting state

`step-3`: the whole deck works. `explain(card, question)` in
`backend/agent.py` returns the card's own reason. No model, no key.

## Scope

In: the agent, its two tools, the follow-up chips and box, the limits, the
seam tests will use.
Out: suggestions from a project description and the config summary
(ISSUE-5), deploys and a settings module (ISSUE-6), tests around the agent
and a guardrail (ISSUE-7). The config builder does not change.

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
- `chat_model()` in `backend/agent.py`: LangChain's `ChatOpenAI` pointed at
  OpenRouter (`base_url="https://openrouter.ai/api/v1"`), `temperature=0`,
  `max_tokens` from "ask me first", and
  `extra_body={"reasoning": {"effort": "low"}}` (this model thinks first;
  low effort halves the wait). ISSUE-5 reuses it.
- Two tools, reading `backend/data/`:
  - `lookup_rule(code)`: the rule's `name`, `summary` and, if present,
    `explanation` from `rules.json`, or "unknown code";
  - `who_uses(code)`: from `projects.json`, how many of the surveyed projects
    turn the rule on and their names; for a rule in its `default` list (Ruff
    turns it on with no config), say so instead.
- The agent: `langchain.agents.create_agent` with both tools and
  `response_format` set to a Pydantic model with `explanation: str` and
  `follow_ups: list[str]` (two or three short questions). The system prompt
  gives the card (question, both options with their code, recommended option
  and reason, `rules`), tells the model to look up the card's `rules` before
  it answers, and to write plain text.
- The seam, exactly this shape so later steps can rely on it:
  - `build_explainer(model=None)` in `agent.py` returns a function
    `explain(card, question, history) -> dict` with keys `explanation`,
    `rules` (the codes `lookup_rule` was actually called with, from the
    agent's tool messages, not from the model's text) and `follow_ups`. With
    no `model` it uses `chat_model()`.
  - `create_app(explainer=None)` in `main.py` uses that function, or builds
    the real one on first use. Without a key, `/api/explain` answers 503
    with a message naming `OPENROUTER_API_KEY`; the other routes work.
- Limits, checked before any model call (a refused request makes no model
  call): `question` at most 500 characters, `history` at most 6 turns of
  `{"role": "user" | "assistant", "content": str}`, each `content` at most
  2000 characters. Over a limit: 422.
- Page: "I don't know" shows the explanation (`MessageResponse`), the rules
  looked up (`Badge`s) and the follow-ups as `Suggestion` chips; a chip or
  the box under it asks a follow-up with the turns so far. Show a `Loader`
  while waiting. Clear the thread when the card changes.

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass.
- With the key in `backend/.env`:

  ```bash
  curl -s -X POST localhost:8000/api/explain -H 'content-type: application/json' -d '{"cardId":"print"}'
  #   an explanation, "rules" includes T201, two or three follow_ups
  curl -s -X POST localhost:8000/api/explain -H 'content-type: application/json' \
    -d '{"cardId":"print","question":"Which big projects flag print?","history":[{"role":"assistant","content":"T201 flags print."}]}'
  #   names projects from the survey
  python3 -c "import json; print(json.dumps({'cardId':'print','question':'x'*501}))" > /tmp/long.json
  curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:8000/api/explain -H 'content-type: application/json' -d @/tmp/long.json
  #   422
  ```

- With `backend/.env` moved away and the API restarted: `/api/explain`
  answers 503 naming `OPENROUTER_API_KEY`; `/api/config` still works.
- In the page: "I don't know" on a card shows an explanation, its rule codes
  and follow-up chips; a chip gets an answer.
- Report the changed-line count from `AGENTS.md`.
