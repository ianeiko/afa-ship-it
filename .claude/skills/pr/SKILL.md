---
name: pr
description: Open a draft PR for the current branch whose body is a short review guide (look here first, what I'd question, how it was checked, the /verify report), with the /verify screenshots attached.
---

# /pr

1. Run `/verify` if it hasn't run since the last change. Keep its report
   and the screenshot paths. Don't open a PR on a failing report without
   saying so in the title (`[failing /verify]`).
2. Read the diff against `main` (`git diff main...HEAD`, plus anything
   uncommitted) and the step's `ISSUE-n.md`. Commit what's left, then
   `git push -u origin HEAD`.
3. Write the body to `.verify/pr-body.md` in this shape. Short: a reviewer
   reads it in two minutes.

```markdown
<one or two sentences: what the PR does and which ISSUE it closes>

## Look here first
- `path:line`: why this is the line that matters (2 to 4 items, the riskiest first)

## What I'd question
- choices a reviewer might push back on, assumptions, what's left out

## How it was checked
- the commands run and their results; the acceptance checks, one line each

## /verify report
<the report, as printed, in a ```text block>

Changed lines: <the number from the AGENTS.md command> (budget <n>)
```

4. `gh pr create --draft --base main --title "<ISSUE-n: title>" --body-file .verify/pr-body.md`
5. Attach each screenshot `/verify` made:
   `gh pr edit <n> --attach '.verify/playwright/<file>.png#<what it shows>'`.
6. Print the PR URL.
