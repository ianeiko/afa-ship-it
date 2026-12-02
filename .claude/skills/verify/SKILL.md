---
name: verify
description: Check a change in Lint Picker the same way every time - static checks, both servers, the current issue's acceptance checks. Use before reporting any issue as done.
---

# Verify

Run every step in order. Stop at the first failure, fix it if it is inside
the issue's scope, and run the steps again from the start.

1. Static checks, from the repo root:

   ```bash
   (cd backend && uv run ruff check && uv run ruff format --check && uv run pytest -q)
   (cd frontend && npx next typegen && npx tsc --noEmit && npm run lint)
   ```

2. If `lsof -i :8000 -i :3000` shows anything, stop and report it: another
   copy would answer for this one. Otherwise start both servers in the
   background (as in `AGENTS.md`) and wait until each answers:

   ```bash
   (cd backend && uv run uvicorn main:app --port 8000)   # background
   (cd frontend && npm run dev)                          # background
   curl -sf localhost:8000/api/cards > /dev/null && curl -sf localhost:3000 > /dev/null
   ```

3. Find the current issue: branch `step-n` (`git branch --show-current`)
   means `ISSUE-n.md`; if unclear, ask. Run every item
   under its "Acceptance checks", against the running servers where they
   need them. Skip only a check that needs a human (say which).

4. Stop both servers, even after a failure.

Report each step as pass or fail, with the failing output.
