# Data

- `cards.json`: 34 decisions, most popular first. A config with no picks is
  Ruff 0.17.6's default (about 400 rules chosen by category, including
  `I001`, `B008` and `BLE001`; list them with
  `uvx ruff@0.17.6 check --show-settings <any file>`).
  - Each card has two options, `a` and `b`. An option adds rules
    (`extendSelect`), removes rules (`ignore`) or sets a setting
    (`settings`). A setting key without a dot goes at the top of the config
    (`line-length`); a dotted key names its table (`lint.pydocstyle.convention`
    goes in `[lint.pydocstyle]`, `format.quote-style` in `[format]`); a value
    that is a mapping is a table of its own (`lint.per-file-ignores`). No two
    cards write the same setting.
  - Each option's `code` is written in that option's style: clean under a
    config with that option, while the other option's code is flagged by the
    card's `rules` (or reformatted, for the formatter settings).
  - `rules`: the rule codes to look up when explaining the card.
  - `usedBy`: how many of the surveyed projects make the stricter choice,
    with up to three names. `recommended` is what most of them do, except
    that a rule Ruff turns on by default is never recommended off.
- `projects.json`: the 26 surveyed projects (repo, config file, commit);
  for every rule beyond Ruff's default, which of them turn it on (`enabled`,
  indexes into `projects`); and `default`, the rules Ruff 0.17.6 turns on
  with no config. Each project's config was resolved by Ruff 0.17.6 itself.
- `rules.json`: Ruff's own text for every stable rule in the groups the cards
  use, one rule per line. Every rule has its summary; the rules named in a
  card's `rules` also have their full explanation. Rebuild it from
  `backend/`:

  ```bash
  uvx ruff@0.17.6 rule --all --output-format json \
    | uv run python scripts/build_rules.py > data/rules.json
  ```

The rule text comes from Ruff 0.17.6 (https://github.com/astral-sh/ruff),
MIT licensed. `RUFF-LICENSE.txt` is Ruff's licence file, copied unchanged,
which the MIT licence asks to keep with the copied text.
