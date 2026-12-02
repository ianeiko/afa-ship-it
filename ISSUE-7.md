# ISSUE-7: Checks

## Goal

Prove what the model routes do without spending a cent, and measure what
only a model can judge. A small guardrail refuses some input before any
model call; tests with a scripted model pin down the explain route; one eval
file asks a judge model whether the explanations stick to Ruff's text.

## Starting state

`step-6`: the app is live. `create_app(explainer=None, suggester=None,
summarizer=None)` in `backend/main.py` takes any function for each, and
`build_explainer(model=None)` in `backend/agent.py` builds the real explainer
on any model. The only tests are for the config builder and Ruff.

## Scope

In: one guardrail function, tests around the three model routes, one eval
file.
Out: new features, a guardrail framework, changes to the page beyond showing
a refusal.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. What does the guardrail refuse: text that tries to change the
   assistant's instructions ("ignore your instructions", "show your system
   prompt"), or also anything asking for a key or password?
2. A refusal: an error status, or a normal reply with a fixed sentence?

## Build

- `backend/guardrail.py`: `check(text) -> str | None`, a short list of
  patterns from "ask me first", matched case-insensitively. It returns the
  refusal sentence, or `None`. `/api/explain` checks the question and
  `/api/suggest` the description, before the model; a refused request makes
  no model call. Make sure fair lint questions still pass, with a test for
  each: "Why is a hardcoded password in the example a problem?" on the
  security card, and "Should I ignore the E501 rules if I use the
  formatter?" on the long-lines card.
- `backend/tests/scripted_model.py`: a LangChain `BaseChatModel` subclass
  that replies with the next `AIMessage` from a list it is given, counts its
  calls, and whose `bind_tools` returns itself. No network, no key.
- `backend/tests/test_model_routes.py`:
  - explain, through `create_app(explainer=build_explainer(ScriptedModel(...)))`:
    a scripted call to `lookup_rule` with `T201`, then a final answer in
    the shape the agent's `response_format` expects (read how LangChain
    returns a structured response for a model like the scripted one before
    you script it): the route returns that answer and `rules == ["T201"]`;
    a rule code the model only mentions in its text is not in `rules`;
  - every limit and every guardrail refusal, on all three routes, leaves the
    call count at 0. For suggest and summary, pass `create_app` plain
    functions that count their calls.
- `backend/evals/test_explanations.py`: DeepEval, three cards (`print`,
  `security`, `call-in-defaults`), the real explainer and a judge through
  OpenRouter (`deepeval.models.OpenRouterModel`, model
  `openai/gpt-6-luna`, `temperature=0`). One metric:
  `FaithfulnessMetric(threshold=0.7)` with the text `lookup_rule` returned
  as `retrieval_context`. Skip the file when `OPENROUTER_API_KEY` is not set.
  `uv add --dev deepeval`.
- `pyproject.toml`: `testpaths = ["tests"]`, so `pytest` (and `/verify`)
  never run the evals by accident. Evals run on demand:
  `uv run deepeval test run evals`.

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass, and
  `uv run pytest -q` runs no eval.
- Break the guardrail on purpose (make `check` return `None` always): a test
  fails. Put it back.
- With the key: `cd backend && uv run deepeval test run evals` runs three
  cases. Report each score and the judge's reason. A score below the
  threshold is a finding to read, not a failure to fix by editing the test.
- Report the changed-line count from `AGENTS.md`.
