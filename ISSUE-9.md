# ISSUE-9: Traces and an eval loop

## Goal

See what each model call did, and fix a prompt from a real failure with
numbers to show for it. Every environment sends traces to LangSmith; a
dataset built from a failing trace and a judge given the facts score the
summary prompt before and after one change; a launch checklist records
what the live app does.

## Starting state

`step-8`: the app is live, CI runs the static checks on every PR. The
summary prompt in `backend/assist.py` never tells the model what Ruff's
default is, so the model answers from memory. On the live app it got this
wrong: trace `01a23790-a315-77f2-9615-38c02a797635` (LangSmith project
`default`) says "Ruff does not sort imports by default". It does: `I001` is
in `default` in `backend/data/projects.json`, the rules Ruff 0.17.6 turns
on with no config. That trace's picks are the recommended option on every
card. Measured on `step-7`: 4 of 20 summaries of those picks say something
false about Ruff's default.

## Scope

In: tracing in three environments, one dataset script, one evaluator, two
experiments, the fix to the summary prompt, a launch checklist.
Out: changes to `backend/evals/test_explanations.py`, the explain and
suggest prompts, the page.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. May the run deploy to production at the end (`vercel deploy --prod`)?

## Build

- Tracing. LangSmith's library reads its own variables (`LANGSMITH_TRACING`,
  `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`); `backend/settings.py` stays the
  only app code that reads the environment, and its `load_dotenv` already
  puts `backend/.env` into the environment locally. One LangSmith project
  per environment: `lint-picker-local`, `lint-picker-preview`,
  `lint-picker-production`.
  - Local: I put `LANGSMITH_API_KEY` in `backend/.env`. Append
    `LANGSMITH_TRACING=true` and `LANGSMITH_PROJECT=lint-picker-local` to it
    if they are missing (check with `grep -q '^NAME=' backend/.env`; never
    open or print the file).
  - Vercel, through the CLI as in ISSUE-6, every time with `--force`: pipe
    `LANGSMITH_API_KEY` from `backend/.env` into
    `vercel env add LANGSMITH_API_KEY preview,production --sensitive --force`;
    set `LANGSMITH_TRACING` to `true` for both, and `LANGSMITH_PROJECT` once
    per environment (`printf lint-picker-preview | vercel env add LANGSMITH_PROJECT preview --force`).
  - A trace holds the text the user typed: the question, the project
    description. Say so in `LAUNCH.md`.
  - Find out whether production traces arrive, and how late. A serverless
    function may stop before LangChain's background thread sends them; if
    they are missing or minutes late, call
    `langchain_core.tracers.langchain.wait_for_all_tracers()` after each
    model route. Don't add it if traces arrive without it.
- `backend/evals/summary_dataset.py`: creates (or replaces) the LangSmith
  dataset `lint-picker-summaries`, about ten examples, each
  `{"inputs": {"picks": {...}}}`. One is the failing trace's picks, with
  `metadata={"source_trace": "01a23790-a315-77f2-9615-38c02a797635"}`; the
  rest are pick sets where most cards keep Ruff's default (fixed seed).
- `backend/evals/summary_eval.py`: one experiment per run on that dataset,
  the real summarizer (`build_summarizer`, with the config from
  `build_config`) as the target, three repetitions, and one evaluator: a
  judge model through OpenRouter (`chat_model` from `agent.py`, structured
  output) that receives the summary **and**, for every picked card, its
  `rules` and whether each is in Ruff's default. The judge is the same
  model that made the false claim, so it must be handed the facts. Score 1
  when the summary states nothing false about what Ruff does by default,
  else 0, with the false sentence as the comment. Print the experiment's
  name, URL and mean score. Take the dataset and experiment calls from the
  current LangSmith docs and the installed SDK, not from memory.
- The loop, in this order: run `summary_eval.py` on the current prompt;
  change the summary prompt in `assist.py` so it gives the model the fact
  (for each picked card, which of its rules Ruff turns on by default);
  run `summary_eval.py` again. Report both scores. If the second does not
  score higher, say so; don't tune the judge or the dataset to make it.
- `LAUNCH.md`, a short checklist filled in with numbers from the deploy:
  is it up and which commit (`/api/health`); what one "I don't know" call
  did, from its trace (steps, tokens, cost, seconds); how long the trace
  took to arrive; what the server logged (`vercel logs`).

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass, and
  `uv run pytest -q` passes with no `OPENROUTER_API_KEY` and no
  `LANGSMITH_API_KEY` in the environment or `backend/.env` (move the file
  aside for this run, then put it back).
- `git diff HEAD -- backend/evals/test_explanations.py` is empty.
- `vercel env ls` lists `LANGSMITH_API_KEY` (`Secret`), `LANGSMITH_TRACING`
  and `LANGSMITH_PROJECT` for Preview and Production.
- Both experiments exist in LangSmith; report their names, URLs and mean
  scores.
- One summary call on the deploy produces a trace in
  `lint-picker-production` (or `lint-picker-preview`); report how long it
  took to arrive.
- Report the changed-line count from `AGENTS.md`.
