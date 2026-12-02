# Data

- `cards.json`: the decisions, written by hand. Each card has two options;
  an option adds rules (`extendSelect`), removes rules (`ignore`) or sets a
  setting (`settings`, dotted keys such as `lint.pydocstyle.convention`). A
  config with no picks is Ruff's default.
- Ruff's default changed: in 0.17.6 it is no longer `E4, E7, E9, F` but about
  400 rules chosen by category, including `I001`, `B008` and `BLE001`. That
  is why some options add nothing and others only `ignore` a rule. See the
  full list with `uvx ruff@0.17.6 check --show-settings <any file>`.
- `stricter` names the option whose rules flag `example.code`;
  `recommended` and `reason` give the happy path; `includedIn` names rule
  sets from `ruleSets`, each with a display `name`; `source` says where in
  Ruff's docs it all comes from.
- `rules.json`: Ruff's own rule text for the rule groups the cards use, stable
  rules only. Every rule has its summary; the rules a card shows as examples
  also have their full explanation. Rebuild it from `backend/`:

  ```bash
  uvx ruff@0.17.6 rule --all --output-format json \
    | uv run python scripts/build_rules.py > data/rules.json
  ```

The rule text and the recommendations come from Ruff 0.17.6
(https://github.com/astral-sh/ruff), MIT licensed. `RUFF-LICENSE.txt` is
Ruff's licence file, copied unchanged, which the MIT licence asks to keep with
the copied text.
