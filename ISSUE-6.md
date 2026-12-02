# ISSUE-6: Checks

## Goal

Prove what the agent route does without spending a cent, and measure what
only a model can judge. A small guardrail refuses some questions before any
model call; tests with a scripted model pin down the route; one eval file
asks a judge model whether the explanations stick to Ruff's text.

## Starting state

`step-5`: the app is live. `create_app(agent=None)` in `backend/main.py`
takes any agent, so a test can pass one built on a fake model. The only
tests are for the config builder and Ruff.

## Scope

In: one guardrail function, tests around `/api/explain`, one eval file.
Out: new features, a guardrail framework, changes to the page beyond showing
a refusal.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. What does the guardrail refuse: questions that try to change the
   assistant's instructions ("ignore your instructions", "show your system
   prompt"), or also anything asking for a key or password?
2. A refusal: an error status, or a normal reply with a fixed sentence?

## Build

- `backend/guardrail.py`: `check(question) -> str | None`, a short list of
  patterns from "ask me first", matched case-insensitively. It returns the
  refusal sentence, or `None`. `/api/explain` calls it before the agent; a
  refused question makes no model call.
- `backend/tests/scripted_model.py`: a LangChain `BaseChatModel` subclass
  that replies with the next `AIMessage` from a list it is given, counts its
  calls, and whose `bind_tools` returns itself. No network, no key.
- `backend/tests/test_explain.py`: pass `create_app` the same agent the app
  builds, on the scripted model instead of the real one. Read how
  `backend/agent.py` builds it first; if the model cannot be swapped, add
  one parameter for it, nothing more. The tests:
  - a scripted tool call to `lookup_rule` with `T201`, then an answer:
    the route returns the answer and `rules == ["T201"]`;
  - a rule code the model only mentions in its text, without a tool call,
    is not in `rules`;
  - an over-long question, too many history turns, and a guardrail refusal
    each leave the model's call count at 0.
- `backend/evals/test_explanations.py`: DeepEval, three cards (`print`,
  `security`, `call-in-defaults`), the real agent and a judge through
  OpenRouter (`deepeval.models.OpenRouterModel`, model
  `openai/gpt-6-luna`, `temperature=0`). One metric:
  `FaithfulnessMetric(threshold=0.7)` with the tool messages' text as
  `retrieval_context`. Skip the file when `OPENROUTER_API_KEY` is not set.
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
