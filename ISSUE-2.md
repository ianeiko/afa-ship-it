# ISSUE-2: Dark mode

## Goal

A reader can switch the page to dark mode and back, and the choice sticks
on the next visit. The PR shows it working before you read a line of the
diff.

## Starting state

Your step 1 kit includes the project `/verify`, the launch recipe it shares
with `/run`, Playwright tests and MCP, and the PR skill.
The preset in `frontend/app/globals.css` already defines `.dark` colours;
nothing turns them on.

## Scope

In: one toggle in the page header, the `.dark` class on `<html>`, the
choice remembered in the browser.
Out: changing any colour, radius or font in `globals.css` (the look is
fixed; see `AGENTS.md`), backend changes.

Budget: 80 changed lines (the command in `AGENTS.md`).

## Ask me first

1. Should the first visit follow the system setting (`prefers-color-scheme`)
   or always start light?

## Build

- A shadcn `Button` (icon or text) in the header that toggles `.dark` on
  `document.documentElement` and stores the choice in `localStorage`.
  Reading storage can throw (private windows); fall back to the default.
- No flash of the wrong theme on load: set the class before the page paints.

## Acceptance checks

- `/verify` reports passing page checks and shows the page in both themes,
  with a screenshot of each.
- In dark mode the digest text, the links and the day buttons are readable
  in the dark screenshot.
- Reload in dark mode: the page stays dark.
- `git diff` touches no colour values in `globals.css`.
- The PR skill opens a draft PR with both screenshots attached.
- Report the changed-line count from `AGENTS.md`.
