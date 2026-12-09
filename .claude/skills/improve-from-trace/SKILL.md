---
name: improve-from-trace
description: Turn one bad digest's LangSmith run into a prompt fix scored before and after on the same frozen examples, with a draft PR. Usage `/improve-from-trace <run URL>`. Calls the real model: costs money.
---

# /improve-from-trace <run URL>

Run from `backend/`. `LANGSMITH_API_KEY` and `OPENROUTER_API_KEY` come
from `backend/.env`; never print or open it.

1. **Read the run.** Look at its final digest and say what is wrong in one
   line. If no check in `checks.py` catches it, add one there, with a test
   in `tests/test_checks.py` that fails on the bad digest and passes on a
   good one. `uv run pytest -q`.
2. **Freeze it.** `uv run python evals.py save '<run URL>'`. The example
   holds the request, the run's day and every tool output, so a replay
   reads the same issue on any day; a call the run never made gets the real
   tool with no issues. Note the dataset name and URL it prints.
3. **Say the cost, then wait for a yes** unless already approved: runs =
   examples in the dataset × repetitions (default 3) × 2 rounds; each run
   is about two model calls.
4. **Score before.** `uv run python evals.py score before`. Keep the
   command and its output.
5. **Change the prompt.** The smallest edit to `prompts/digest.md` that
   names the fix. Nothing else changes: not the tools, not the model.
6. **Score after**, on the same examples: `uv run python evals.py score after`.
   No third round: if it isn't better, say so.
7. **Screenshots.** For `before` and `after`, start the page with the
   digests that round wrote (`.verify/evals/<label>/<date>.md`):
   `OFFLINE_DIGESTS=$PWD/../.verify/evals/<label> ../.claude/skills/verify/scripts/servers.sh up`,
   open the bad run's date in Playwright MCP, `browser_take_screenshot`
   with `fullPage: true` and
   `filename: ".verify/playwright/<label>-<date>.png"`, then `servers.sh down`.
8. **PR.** Run `/pr`. Under "How it was checked" put both score blocks,
   the dataset name and URL, and the `git diff` of `prompts/digest.md`;
   attach both screenshots. If the after score is not higher, say so in the
   first line.
