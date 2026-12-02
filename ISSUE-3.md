# ISSUE-3: Cards

## Goal

The whole deck works: every card, in order, with back and change, and the
server builds the full config from any set of picks. Tests run the real
Ruff to prove the config it builds is one Ruff accepts.

## Starting state

`step-2`: the first card only; the builder handles `extendSelect` and
`ignore` but not `settings`; lint, a lint hook and `/verify` are in place.

## Scope

In: the full builder, the deck on the page, a copy button, tests.
Out: a model, deploys. Do not change `cards.json`.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. After the last card, what does the page show: the last card with its
   pick, or a short "done" note above the config?
2. Moving between cards: Back and Next buttons, or a numbered row of all
   cards to jump to any?

## Build

- Builder, in `backend/`: add each option's `settings`. A key without a dot
  goes at the top (`line-length = 88`); a dotted `lint.` key goes in its
  table (`lint.pydocstyle.convention` → `[lint.pydocstyle]`,
  `convention = "google"`); a value that is a mapping becomes a table of its
  own (`lint.per-file-ignores`). The config holds only the cards picked so
  far.
- Regenerate `backend/ruff.toml` from the builder's output for the
  recommended option of every card, so the two match exactly.
- Page: one card at a time, in the order `GET /api/cards` gives, with
  "1 of 12" style progress. Show the rule codes from `example.rules` next to
  the example. Picking moves to the next card; going back shows the earlier
  pick and lets you change it. Picks live in the page's state; every change
  sends all picks to `POST /api/config`. A "Copy" button copies the config.
- Rule sets: `GET /api/cards` also returns `ruleSets` from `cards.json`.
  Each card says which rule sets include its stricter option, by their
  `name` (from `includedIn`), or "In no common rule set" when the list is
  empty.
- Tests in `backend/tests/`, using the Ruff installed in the venv (find its
  binary with `from ruff.__main__ import find_ruff_bin`):
  - every selector in `cards.json` (in `extendSelect`, `ignore`, `example.rules`
    and `per-file-ignores`) matches at least one rule in the output of
    `ruff rule --all --output-format json`;
  - the configs for all-`a`, all-`b` and all-recommended picks are each
    accepted by `ruff check --config <file> <a small .py file>` (exit code 0
    or 1; 2 means Ruff rejected the config);
  - the all-recommended config equals `backend/ruff.toml`.

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass, including the
  new tests.
- Open http://localhost:3000: click the recommended option on every card;
  the config at the end is the same text as `backend/ruff.toml`.
- The imports card names Ruff's default and the docs' starter set; the
  security card says "In no common rule set".
- Go back to "Line length 88 or 100?", pick 100: the config says
  `line-length = 100` and keeps every other pick.
- Report the changed-line count from `AGENTS.md`.
