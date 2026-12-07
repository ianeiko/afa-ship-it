# Launch checklist

Filled in from the production deploy of 2026-12-07
(`afa-ship-it-rehearsal-7xrfancsv`, aliased to afa-ship-it-rehearsal.vercel.app).

- [x] **Up.** `GET /api/health` → `{"ok":true,"version":"dev"}`. The version
  reads `dev` because `vercel deploy` from the CLI sets no
  `VERCEL_GIT_COMMIT_SHA`. The deploy was built from `step-9` on top of
  `20c269c` with the step-9 changes not yet committed. A deploy from a git
  push would show the commit.
- [x] **One "I don't know" call** (`POST /api/explain {"cardId":"print"}`),
  from its trace in `lint-picker-production`: 5 steps (model → `who_uses` →
  model → `lookup_rule` → model), 1,961 tokens (1,718 in, 243 out), $0.00029,
  2.84 s in the agent (3.3 s end to end at the client).
- [x] **Trace delay.** Before the fix, the explain trace showed up with its
  first model call but stayed `pending` for about 5.5 minutes, because the
  function froze before LangChain's background thread sent the rest. Now
  every model route calls `wait_for_all_tracers()` before it returns, and
  both the summary and explain traces arrive complete within about 11 s.
- [x] **Server log** (`vercel logs`): one `λ POST` line per route, plus one
  `HTTP Request: POST https://openrouter.ai/api/v1/chat/completions "200 OK"`
  per model call (3 for explain, 1 for summary). No errors (`--level error`
  is empty). No keys or user text in the log.
- [x] **Tracing everywhere.** `LANGSMITH_API_KEY` (sensitive),
  `LANGSMITH_TRACING=true` and `LANGSMITH_PROJECT` are set for Preview
  (`lint-picker-preview`) and Production (`lint-picker-production`), and in
  `backend/.env` locally (`lint-picker-local`).
- [x] **Privacy.** A trace holds the text the user typed: the follow-up
  question on a card and the project description for suggested picks.
  Anyone with access to the LangSmith workspace can read it.
