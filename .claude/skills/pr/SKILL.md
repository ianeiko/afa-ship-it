---
name: pr
description: Check this branch and open a draft PR whose body is a review guide with screenshots. Use when the user says /pr, "open a PR" or "ready for review".
---

# Open a draft PR with a review guide

The reviewer reads the body before the diff. Report results as they came
out: a failure goes in the body as a failure.

1. **Static checks** (no key); fix failures before going on:
   ```bash
   cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest -q
   cd frontend && npm run lint && npm run typecheck
   ```
2. **Page checks:** `scripts/servers.sh up` (offline, prints PAGE_URL),
   then `cd frontend && PAGE_URL=<page> npm run check`. Screenshots land
   in `.verify/playwright/`.
3. **`/verify`** (Claude Code's own) with one sentence on what the branch
   should change on the page. It launches through `run-tldr-digest`. Keep
   what it saw and its screenshots. Then `scripts/servers.sh trace` and
   `scripts/servers.sh down`. Never write `.claude/skills/verify/`.
4. **Size:** the command in `AGENTS.md`.
5. **The PR:** push, then
   `gh pr create --draft --title "ISSUE-n: <what changed>" --body-file <file>`,
   then attach each PNG: `gh pr edit <n> --attach <png>`. The body:

```markdown
## Look here first
<the 1-3 files or hunks that carry the change, and why>

## What I'd question
<choices a reviewer may disagree with, shortcuts, anything unverified>

## How it was checked
| Command | Result |
|---|---|
| <each command from steps 1-2> | <its last line> |

**What `/verify` saw:** <what it did on the page and what it found>
**Trace:** <requests and tool calls from `scripts/servers.sh trace`>
**Size:** <changed lines> of <budget>
```

Reply with the PR URL and one line per check.
