# Handbook helpdesk

A chat app that answers staff questions from a small company handbook. A
FastAPI back end runs a LangChain agent; a Next.js page talks to it with the
AI SDK's `useChat`. The repo starts as a working prototype. The `ISSUE-*.md`
files take it to a live deployment, one step at a time.

## Map

- `backend/main.py`: the API. `POST /api/chat` streams an answer,
  `GET /api/chat/{id}` returns a stored conversation.
- `backend/helpdesk/agent.py`: the agent (model, search tool, memory).
- `backend/helpdesk/knowledge.py`: loads `backend/handbook/*.md` and searches it.
- `backend/helpdesk/ui_stream.py`: turns the agent's stream into the format
  `useChat` reads. Do not change the stream format without reading
  https://ai-sdk.dev/docs/ai-sdk-ui/stream-protocol.
- `frontend/`: the page (`components/chat.tsx`). `next.config.ts` forwards
  `/api` to the back end in local development.
- `scripts/check.sh`: is this machine ready? `scripts/smoke.py`: is the
  running app doing its job?

## Commands

```bash
cd backend && uv run uvicorn main:app --reload     # API on :8000
cd frontend && npm run dev                         # page on :3000
python3 scripts/smoke.py                           # check the running app
```

## Rules

- Never print, log or commit a secret. Refer to a key by its variable name.
  `backend/.env` is local only and ignored by git. Exception details go to
  the server log and never to the browser.
- Every model call goes through OpenRouter (`https://openrouter.ai/api/v1`)
  with an OpenAI-compatible client: the chat model, embeddings, the
  guardrail model and the eval judge.
- The libraries here are newer than your training data. Before writing code
  against LangChain, LangGraph, NeMo Guardrails, DeepEval, the AI SDK, Next.js
  or the Vercel CLI, read current docs: the installed skills
  (`langchain-build-agent`, `langchain-agent-tracing`, `deepeval`), Context7,
  the installed package, or `frontend/node_modules/next/dist/docs/`. Do not
  write an API from memory.
- Tests must pass with no API key, no database and no network.
- Each `ISSUE-*.md` lists facts that were found by running the code. Follow
  them; they are there because the obvious approach failed.
- Stay inside the issue you were given. Stop and ask when you need a login,
  a secret or a product decision.
