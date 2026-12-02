# ISSUE-3: secrets, Postgres and the deploy

**Goal:** the app is live at a Vercel URL. The page and the API are one Vercel
project. Conversations and handbook vectors are in Postgres. No secret is in
git, in a log or in the browser.

**Starting state:** ISSUE-1 and ISSUE-2 are done. Everything lives in the
Python process: a restart forgets every conversation, and each start embeds the
handbook again.

**Scope:** settings, database, deploy config and the deploy. Tracing and the
health endpoint are ISSUE-4.

## Your steps (Claude cannot do these)

- `vercel login`, in your own terminal.
- Add Supabase to the project from the Vercel Marketplace and accept its
  terms in the browser.
- Type secret values yourself when a command asks. Never paste a key into
  the chat.
- Decide when to go to production.

## Part A: settings and secrets

1. `backend/helpdesk/settings.py`: the only module of the app that reads
   the environment. It fails at start with a message that names each missing
   variable and never shows a value. The eval file may still check that the
   key exists, to skip itself.
2. `VERCEL_ENV` is `preview` or `production` on Vercel. There, `POSTGRES_URL`
   is required: a deployed copy must not fall back to memory, because every
   instance would hold different conversations. Locally it stays optional.
3. `backend/.env.example` lists every variable with a one-line comment and no
   values.
4. Tests (no key): a missing key names the variable; the error never contains
   a value; `production` without `POSTGRES_URL` refuses to start. In tests,
   stop `load_dotenv` from reading a real `.env`.
5. Check and report:
   - `git check-ignore backend/.env` prints the path
   - `git log -p | grep -cE "sk-or-v1-[A-Za-z0-9]{16,}"` prints 0 (the
     pattern needs the key's long tail, or it matches this file)
   - `grep -rn "NEXT_PUBLIC_" frontend/ --include=*.ts --include=*.tsx` finds
     no key: anything with that prefix is sent to the browser

## Part B: Postgres

1. `uv add langchain-postgres langgraph-checkpoint-postgres "psycopg[binary,pool]"`.
2. `backend/helpdesk/db.py`, the only module that connects:
   - memory: `AsyncPostgresSaver` on an `AsyncConnectionPool` with
     `min_size=0`, `max_size=3`, `open=False`,
     `kwargs={"autocommit": True, "prepare_threshold": None, "row_factory": dict_row}`
     and `check=AsyncConnectionPool.check_connection`
   - vectors: `PGEngine.from_connection_string("postgresql+psycopg://...",
     connect_args={"prepare_threshold": None}, pool_size=1, pool_pre_ping=True)`
     and `PGVectorStore.create(engine, embeddings, "handbook_chunks")`
   - vector size 1536 for `openai/text-embedding-3-small`
3. `python -m helpdesk.setup_db`: creates the memory tables
   (`checkpointer.setup()`), creates the vector table, embeds the handbook and
   stores it. It uses `POSTGRES_URL_NON_POOLING` when set. It is safe to run
   again: it replaces the handbook table. The app never creates tables:
   schema changes are a deploy step, not a request step.
4. `main.py` picks Postgres when `POSTGRES_URL` is set, memory otherwise.

### Facts found by running it (against Supabase, from a laptop and from Vercel)

- `POSTGRES_URL` is Supabase's pooler on port 6543 and carries an extra
  query parameter, `supa=base-pooler.x`. psycopg refuses the string as it
  comes: `invalid URI query parameter: "supa"`. Keep only the parameters
  libpq knows (`psycopg.pq.Conninfo.get_defaults()`), and test that function.
- The pooler does not support prepared statements (Supabase's docs say so).
  With preparing on (`prepare_threshold=0`), 5 of 6 connections failed with
  `prepared statement "_pg3_0" already exists`. With `prepare_threshold=None`
  none did. Set it everywhere, including SQLAlchemy's `connect_args`.
- `AsyncPostgresSaver.from_conn_string` connects with `prepare_threshold=0`
  (see `langgraph/checkpoint/postgres/aio.py`). Build the pool yourself.
- `POSTGRES_URL_NON_POOLING` is the same host on port 5432. Use it for
  `setup_db`. The run took 17 seconds.
- Supabase has pgvector 0.8 available; creating the vector table turns it on.
- With these settings a conversation survived a server restart, and search
  returned the right handbook page.

## Part C: the deploy

1. `vercel.json` in the repo root, with Vercel Services (beta):

   ```json
   {
     "$schema": "https://openapi.vercel.sh/vercel.json",
     "services": {
       "frontend": { "root": "frontend/" },
       "backend": { "root": "backend/", "entrypoint": "main:app" }
     },
     "rewrites": [
       { "source": "/api/(.*)", "destination": { "service": "backend" } },
       { "source": "/(.*)", "destination": { "service": "frontend" } }
     ]
   }
   ```

   The `/api` prefix is not removed: FastAPI receives `/api/chat`, as it does
   locally.
2. `vercel dev --local` runs both services on one port with no account.
   Run the smoke check against it before deploying.
3. `vercel link`, then add Supabase: `vercel integration add supabase`. It
   sets `POSTGRES_URL` and `POSTGRES_URL_NON_POOLING` in the project.
4. `vercel env add OPENROUTER_API_KEY production,preview --sensitive`. A
   sensitive value can be written and never read back.
5. To run `setup_db` from your laptop, pull the database variables with
   `vercel env pull backend/.env.vercel`, copy `POSTGRES_URL` and
   `POSTGRES_URL_NON_POOLING` into `backend/.env` (one variable per line;
   make sure the file ended with a newline first), delete the pulled file,
   list the variable names to check, and run
   `cd backend && uv run python -m helpdesk.setup_db`.
6. `vercel deploy --prod` goes live. Wait a few seconds: the short public
   URL serves the previous deployment for a moment. Then run the smoke check
   against it. For later changes, plain `vercel deploy` gives a preview:
   open it in a browser where you are logged in to Vercel, then promote
   with `--prod`. (Vercel's docs: the first deployment of a new project is
   always a production deployment.)

### Facts found by running it (Vercel CLI 62)

- This `vercel.json` deployed both services as one project, and
  `vercel dev --local` ran them together.
- `vercel integration add supabase` stops the first time with
  `integration_terms_acceptance_required` and a link. I open the link and
  accept the terms; then the same command succeeds and connects the database
  to the project. It sets 18 variables. Vercel stores them as readable
  config, and `vercel env pull` writes them out with their values, although
  they include the database password and Supabase's service keys. Treat the
  pulled file as a secret and delete it when you are done.
- `printf %s "$VALUE" | vercel env add NAME production,preview --sensitive --yes`
  adds a secret without the value appearing on screen. Newer CLI versions
  also accept `--environment`; check `vercel env add --help`.
- `vercel link` creates `.vercel/` and a root `.env.local` holding a Vercel
  token, and appends `.vercel` and `.env*` to `.gitignore`. Check that
  `git status` shows neither file.
- Run `vercel link` and `vercel deploy` with `--yes` and `< /dev/null`.
  Without a terminal, `vercel deploy` can wait forever. Not every command
  takes `--yes`: `vercel env ls` rejects it.
- Each deployment gets its own long URL, and that URL asks for a Vercel
  login. The short project URL (`https://<project>.vercel.app`) is public
  once you deploy to production. Point the smoke check at the short one.
- The back end is larger than Vercel's standard function size (316 MB in
  the build log), so Vercel installs the Python packages when an instance
  starts. It still fits the 500 MB limit for Python. Keep `deepeval`,
  `pytest` and `ruff` in the dev group: they were not deployed.
- A public URL with a real key behind it spends your OpenRouter credit for
  anyone who finds it. Set a credit limit on the key.

## Acceptance

- [ ] `uv run pytest -q` passes with no `.env`.
- [ ] The three secret checks in Part A pass.
- [ ] `python3 scripts/smoke.py https://<your-app>.vercel.app` has one FAIL,
      the health line (ISSUE-4), and one skip, the storage line that waits
      for it.
- [ ] `cd backend && uv run python -m helpdesk.setup_db` printed two `ok`
      lines against the hosted database.
- [ ] Ask a question on the live page, reload, and the conversation is still
      there. Ask a follow-up that only makes sense with the first question.
- [ ] `vercel env ls` shows the variables; none of their values appears in
      your terminal history, the chat, or git.
