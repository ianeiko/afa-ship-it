# ISSUE-6: From a trace to a prompt fix

## Goal

Start from one bad digest's trace and end with a prompt change that is
scored before and after on the same inputs, in a PR you approve.

The bad digest: the Dec 3 issue's digest prints bare URLs instead of
Markdown links. On the page they are long and can't be clicked, and every
code check still passes.

## Starting state

`step-5`: every digest is traced. `backend/prompts/digest.md` says each
bullet "ends with the story's link" and doesn't say how to write it.

## Scope

In: a project skill `/improve-from-trace <run URL>`, a code check for
Markdown links, a dataset of frozen tool outputs, one prompt change.
Out: changing the tools or the model, a judge model.

Budget: 250 changed lines (the command in `AGENTS.md`).

## Ask me first

1. After the fix, delete the stored digests written by the old prompt, or keep them?

## Build

- `.claude/skills/improve-from-trace/SKILL.md`. Given a run URL it:
  1. reads the run with the LangSmith SDK and saves every tool output from
     it into a dataset, so the example replays the same issue on any day;
  2. scores the current prompt on the dataset with the code checks;
  3. proposes a diff to `backend/prompts/digest.md`;
  4. scores again on the same examples;
  5. opens a draft PR with both scores and a before and after screenshot.
- A code check: every bullet's link is a Markdown link `[text](url)`. A bare
  URL fails it.
- Model calls cost money: say how many runs before starting.

## Acceptance checks

- The page checks pass, and `/verify` finds nothing wrong in the app.
- The new check fails on the stored Dec 3 digest and passes on Dec 7's.
- The PR shows both scores on the same examples. If the second is not
  higher, the PR says so.
- Report the changed-line count from `AGENTS.md`.
