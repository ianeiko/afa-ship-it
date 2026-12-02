# ISSUE-4: after launch

**Goal:** you can answer three questions about the live app in under a minute:
is it up, what did it just do, and what did that cost.

**Starting state:** ISSUE-3 is done. The app is live.

**Scope:** health endpoint, tracing, logging, and a launch checklist with real
numbers. No new features.

## Ask me first

1. Which LangSmith region is my workspace in, EU or US?
2. How slow is too slow: after how many seconds without a first word would I
   want to know? Claude compares my number with the first-word row of the
   checklist and says whether the app is inside it.

## What to build

1. **`GET /api/health`** returns `ok`, `environment` (`VERCEL_ENV`),
   `storage` (`postgres` or `memory`) and `version` (first 7 characters of
   `VERCEL_GIT_COMMIT_SHA`, or `dev` when it is missing or empty). With Postgres it runs `select 1`; if
   that fails, it answers HTTP 503 with `ok: false`. No secrets and no
   connection string in the body.
2. **Tracing.** Add `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in Vercel
   (sensitive). For an EU workspace also
   `LANGSMITH_ENDPOINT=https://eu.api.smith.langchain.com`. LangChain needs no
   code to start tracing.
3. **One log line per chat:** chat id, message length, seconds. Never the
   message text.
4. **Time to the first word.** Measure it with the smoke check. Then pass
   `extra_body={"reasoning": {"effort": "low"}}` to `ChatOpenAI` and measure
   again. Keep the setting only if the answers are still right: run the
   evals.
5. **`NOTES.md`, launch checklist**, filled in from the live app:

   | Check | Where to look | What I measured |
   | --- | --- | --- |
   | Is it up, and which version? | `/api/health` | |
   | Time to first word, before and after the reasoning setting | smoke check | |
   | Total time, against the 300 s limit | smoke check | |
   | What did one question do? | LangSmith trace | steps, tokens, cost |
   | What did the server log? | `vercel logs` | the line for that chat id |
   | Does it refuse an attack live? | smoke check | |
   | Does a broken secret fail safely? | a preview deploy with a wrong key (commands below) | what the user saw, what the log said |

   For the last row: `vercel deploy --yes -e OPENROUTER_API_KEY=wrong < /dev/null`
   gives a preview with a broken key and leaves production alone. Call it with
   `vercel curl /api/chat --deployment <preview-url> --yes -- -s -N -X POST ...`
   and read `vercel logs --deployment <preview-url> --json`.

## Facts found by running it

- LangSmith sends traces from a background thread, and its docs warn that a
  serverless instance can stop before they are sent. After the stream
  finishes, call `wait_for_all_tracers()` from
  `langchain_core.tracers.langchain` (in a `finally`, and off the event loop
  with `asyncio.to_thread`). With that in place our traces arrived from
  Vercel within seconds: 4.0 seconds, 566 tokens and 0.00008 dollars for one
  question. In one test without it, the trace stayed "pending" for minutes
  and was complete ten minutes later: late, not lost.
- Traces land in the LangSmith project `default`, and each carries the chat
  id as `thread_id`. The smoke check prints its chat id so you can find the
  trace and the log line.
- The health endpoint does not test the model key. A preview with a wrong
  key still answered `ok: true`; only a real question shows the failure.
- A trace contains the user's message and the answer. Your log line does
  not. Treat LangSmith as a place where user text lives.
- `openai/gpt-6-luna` thinks first and then sends its whole answer in one
  burst, so the smoke check usually prints a `warn` about text arriving at once. We
  saw the same when calling OpenRouter directly with the plain OpenAI
  client, so it is the model, not Vercel or the app. On a long answer, three
  runs each: the first word came after 6.3 to 6.6 seconds by default, and
  after 3.1, 3.2 and 5.4 seconds with low reasoning effort.
- `VERCEL_GIT_COMMIT_SHA` was empty on CLI deploys from a folder with no
  GitHub remote, even with commits, and filled on a deploy from a folder that has one.
  Treat empty as missing and expect `dev` until then.
- The first request after a quiet period is slow. The back end is larger than
  Vercel's standard function size, so a new instance installs its Python
  packages when it starts (about 3 seconds in our run, visible in the logs as
  "Runtime dependencies installed").
- `vercel logs --since 15m --expand` shows each request with the lines the
  app logged under it. Check `vercel logs --help` for the current flags.
- Vercel's docs give 300 seconds as the longest request on the Hobby plan,
  streaming included.

## Acceptance

- [ ] `python3 scripts/smoke.py https://<your-app>.vercel.app` prints
      `all checks passed`. A `warn` line about text arriving at once is
      usual with this model.
- [ ] The trace for the smoke check's question is in LangSmith. You can see
      the search step, the model calls and the token count.
- [ ] The log line for that chat id is in `vercel logs`, and it does not
      contain the question.
- [ ] `NOTES.md` has the checklist with measured values in every row.
