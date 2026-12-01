# ISSUE-1: tests that need no key

**Goal:** `uv run pytest` passes in a few seconds with no API key, no network
and no database, and it would catch the bugs listed below.

**Starting state:** the prototype has no tests. `import main` reads
`OPENROUTER_API_KEY` and calls OpenRouter to embed the handbook, so nothing can
be tested without a key and a network.

**Scope:** `backend/` only. No guardrails, database or deployment.

## Ask me first

1. The longest message the helpdesk should accept, in characters (default 2000).
2. The sentence the server sends when a run fails (default: "Something went
   wrong while answering. Please try again."). The page shows its own
   sentence; this one is what any other client of the API would get.

## What to build

1. **A seam for the model.** `main.py` gets `create_app(agent=None)`. With no
   argument it builds the real agent when the server starts (FastAPI
   `lifespan`), not at import. Tests pass their own agent. Keep
   `app = create_app()` so `uvicorn main:app` still works.
2. **Test doubles** in `backend/tests/`:
   - a scripted chat model: a `BaseChatModel` subclass whose `_astream` yields
     `AIMessageChunk`s word by word, with `tool_call_chunks` for tool calls, and
     whose `bind_tools` returns itself. It also needs `_generate` and
     `_llm_type`. It must stream, or the streaming path is not tested.
   - offline embeddings: any deterministic `Embeddings` class where texts that
     share words get similar vectors. Leave out very common words ("the",
     "is", "what"), or search ranks the wrong page for some questions.
3. **Tests for behaviour, through the public surface** (`POST /api/chat`,
   `GET /api/chat/{id}`, `to_ui_parts`, the search tool):
   - an answer arrives as `text-start`, several `text-delta`, `text-end`, and
     the stream ends with `data: [DONE]`
   - a tool call reports its input, then its output, in that order
   - the response has `x-vercel-ai-ui-message-stream: v1` and `no-transform` in
     `cache-control`
   - a second message with the same chat id reaches the model together with
     the first; a different chat id does not see it
   - every handbook chunk names its source file, and search returns the right
     file for a question
4. **Two fixes the tests must force.** Write the test, watch it fail, then fix.
   - A failing run sends the exception text to the browser
     (`helpdesk/ui_stream.py`). Send the fixed sentence instead and log the
     exception on the server. The server log is private; the browser is
     not. Test it with an exception whose message contains a made-up
     password, and check the password never reaches the response.
   - Any text is accepted. Refuse an empty message (spaces only counts as
     empty), a message over the limit, and a chat id that is not 8 to 64
     letters, digits, `-` or `_`, with HTTP 422, before the model is called.
     The id rule applies to `GET /api/chat/{id}` too.
5. **Tooling:** `uv add --dev pytest pytest-asyncio ruff`. In `pyproject.toml`
   set `asyncio_mode = "auto"`, `asyncio_default_fixture_loop_scope = "function"`,
   `pythonpath = [".", "tests"]` and `testpaths = ["tests"]`. For ruff:
   `line-length = 100` and `select = ["E", "F", "I", "B", "UP"]`. Lint with
   `uv run ruff check .`.

## Facts found by running it

- `InMemoryVectorStore` needs `numpy`; it is already a dependency.
- `TestClient(create_app(agent=...))` must be used as a context manager, or the
  lifespan does not run.
- Test what a user or the page would see, not which function was called.
  Counting model calls is fine where the count is the behaviour: a refused
  request must cost zero calls.
- With no argument, the smoke check targets the page on port 3000, which
  needs both servers running. For the back end alone use
  `python3 scripts/smoke.py http://127.0.0.1:8000`.

## Acceptance

- [ ] With `backend/.env` renamed away (if you have one) and
      `OPENROUTER_API_KEY` unset, `cd backend && uv run pytest -q` passes.
      Rename the file back afterwards.
- [ ] `uv run ruff check .` is clean.
- [ ] You saw the fix tests fail before the fix. Paste their failure lines
      into your summary.
- [ ] With the app running, `python3 scripts/smoke.py` shows
      `ok    an empty message is refused (HTTP 422, expected 422)`.
- [ ] The page still works: ask a question at http://localhost:3000.
