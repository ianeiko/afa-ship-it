# ISSUE-5: Traces

## Goal

Every digest the model writes is a LangSmith trace: the request, each tool
call, the tokens, the cost and the time, in a separate project for each
environment.

## Starting state

`step-4`: the app is live, with CI and a preview per PR. No tracing.

## Scope

In: LangSmith environment variables locally and on Vercel, one project per
environment, flushing traces before a serverless function returns.
Out: datasets and evals (ISSUE-6), new features.

Budget: 60 changed lines (the command in `AGENTS.md`).

## Ask me first

1. The project names for local, preview and production?

## Build

- LangChain traces on its own when `LANGSMITH_TRACING=true` and
  `LANGSMITH_API_KEY` are set; `LANGSMITH_PROJECT` picks the project. Put
  the key in Vercel the same way as the model key (piped, `--sensitive
  --force`); set `LANGSMITH_PROJECT` per environment.
- On Vercel the function may stop before traces are sent: call
  `wait_for_all_tracers()` after a digest is written.
- A trace holds the request and the digest. Say in `AGENTS.md` who can read
  them (anyone in the LangSmith workspace).

## Acceptance checks

- The page checks pass, and `/verify` finds nothing wrong in the app; tests
  still need no LangSmith key.
- One digest written locally and one on the preview each show up as a trace
  in its own project, with the `fetch_issue` call inside it.
- Report the trace URLs and the changed-line count from `AGENTS.md`.
