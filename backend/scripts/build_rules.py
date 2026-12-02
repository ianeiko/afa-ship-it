"""Build data/rules.json from Ruff's own rule export and data/cards.json.

Run from backend/, with the Ruff version named in data/cards.json:

    uvx ruff@0.17.6 rule --all --output-format json \
        | uv run python scripts/build_rules.py > data/rules.json

Keeps stable rules only, from the rule groups the cards use. Every rule keeps
its summary; only the rules a card shows as examples keep their full text.
"""

import json
import sys
from pathlib import Path

CARDS = Path(__file__).parent.parent / "data" / "cards.json"
KEEP = ("code", "name", "linter", "category", "summary")


def selectors(cards):
    for card in cards:
        for option in card["options"]:
            yield from option["extendSelect"]
            yield from option["ignore"]
        yield from card["example"]["rules"]


def matches(code, selector):
    rest = code.removeprefix(selector)
    return code == selector or (rest != code and rest[:1].isdigit())


def main():
    deck = json.loads(CARDS.read_text())
    rules = [rule for rule in json.load(sys.stdin) if not rule["preview"]]
    wanted = set(selectors(deck["cards"]))
    groups = {r["linter"] for r in rules if any(matches(r["code"], s) for s in wanted)}
    examples = {code for card in deck["cards"] for code in card["example"]["rules"]}
    out = []
    for rule in sorted(rules, key=lambda r: r["code"]):
        if rule["linter"] not in groups:
            continue
        entry = {key: rule[key] for key in KEEP}
        if rule["code"] in examples:
            entry["explanation"] = rule["explanation"]
        out.append(entry)
    data = {"ruffVersion": deck["ruffVersion"], "rules": out}
    sys.stdout.write(
        json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
