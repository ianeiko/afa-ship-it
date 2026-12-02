# ISSUE-3: Cards

## Goal

The whole deck works: all 34 cards in order, with back and change, the code
of the option you're looking at, how many popular projects make each choice,
and a server that builds the full config from any picks. Tests run the real
Ruff to prove the config it builds is one Ruff accepts.

## Starting state

`step-2`: the first card only; the builder handles `extendSelect` and
`ignore` but not `settings`; lint, a lint hook and `/verify` are in place.

## Scope

In: the full builder, the deck on the page, a copy button, a "take the
recommended for the rest" button, tests.
Out: a model, deploys. Do not change `cards.json`.

Budget: 150 changed lines (the command in `AGENTS.md`).

## Ask me first

1. After the last card, what does the page show: the last card with its
   pick, or a short "done" note above the config?
2. Moving between cards: Back and Next buttons, or a numbered row of all
   cards to jump to any?

## Build

- Builder, in `backend/`: add each option's `settings`, as
  `backend/data/README.md` describes: a key without a dot goes at the top
  (`line-length = 88`); a dotted key goes in the table it names
  (`lint.pydocstyle.convention` → `[lint.pydocstyle]`,
  `format.quote-style` → `[format]`); a value that is a mapping becomes a
  table of its own (`lint.per-file-ignores`). TOML booleans are `true` and
  `false`. The config holds only the cards picked so far, in card order.
- Regenerate `backend/ruff.toml` from the builder's output for the
  recommended option of every card, so the two match exactly.
- Page: one card at a time, in the order `GET /api/cards` gives, with
  "1 of 34" style progress. The card shows the code of the option being
  looked at (as step 1 does), its `rules` as `Badge`s, and its `usedBy`:
  "19 of 26 projects choose this, including fastapi, pydantic, pandas" next
  to the stricter option. Picking an option shows its code and records the
  pick; Next goes to the next card (enabled once this one has a pick) and Back returns,
  showing the earlier pick to change. Picks live in the page's state; every
  change sends all picks to `POST /api/config`.
- A "Take the recommended for the rest" `Button` picks the recommended
  option on every card not yet picked and jumps to the end.
- A "Copy" button on the config (`CodeBlockCopyButton`).
- Tests in `backend/tests/`, using the Ruff installed in the venv (find its
  binary with `from ruff.__main__ import find_ruff_bin`):
  - every selector in `cards.json` (in `extendSelect`, `ignore`, `rules`
    and `per-file-ignores`) matches at least one rule in the output of
    `ruff rule --all --output-format json`;
  - the configs for all-`a`, all-`b` and all-recommended picks are each
    accepted by `ruff check --config <file> <a small .py file>` (exit code 0
    or 1; 2 means Ruff rejected the config) without a warning;
  - the all-recommended config equals `backend/ruff.toml`.

## Acceptance checks

- The static checks in `.claude/skills/verify/SKILL.md` pass, including the
  new tests.
- Open http://localhost:3000: press "Take the recommended for the rest" on
  the first card; the config at the end is the same text as
  `backend/ruff.toml`.
- Go back to "Double or single quotes?", pick Single: the code on the card
  switches to single quotes, the config gets `quote-style = "single"` under
  `[format]`, and every other pick stays.
- The pycodestyle card shows "19 of 26 projects".
- Report the changed-line count from `AGENTS.md`.
