---
name: pr
description: Check this branch and open a draft PR whose body is a review guide with screenshots. Use when the user says /pr, "open a PR" or "ready for review".
---

# Open a draft PR with a review guide

1. Reuse the project [`/verify`](../verify/SKILL.md) report and screenshots
   only if they cover this exact change and requested scenario. Otherwise
   run it once with a sentence describing what to check. It handles cleanup.
   Fix static failures before proceeding and rerun `/verify` after edits.
   Report any remaining failures as failures.
2. Measure size with the command in `AGENTS.md`.
3. Push, then `gh pr create --draft --title "ISSUE-n: <what changed>" --body-file <file>`.
   Attach each PNG from the report with `gh pr edit <n> --attach <png>`.

```markdown
## Look here first
<the 1-3 files or hunks that carry the change, and why>

## What I'd question
<choices a reviewer may disagree with, shortcuts, anything unverified>

## How it was checked
<commands and /verify report with results, page observations and trace>
**Size:** <changed lines> of <budget>
```

Reply with the PR URL and one line per check.
