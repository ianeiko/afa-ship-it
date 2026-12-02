"""The configs the builder writes are ones the real Ruff accepts."""

import json
import subprocess
from pathlib import Path

import pytest
from ruff.__main__ import find_ruff_bin

from main import DATA, build_config

RUFF = find_ruff_bin()
CARDS = {
    card["id"]: card for card in json.loads((DATA / "cards.json").read_text())["cards"]
}
PICKS = {
    "all-a": dict.fromkeys(CARDS, "a"),
    "all-b": dict.fromkeys(CARDS, "b"),
    "recommended": {card_id: card["recommended"] for card_id, card in CARDS.items()},
}


def selectors() -> set[str]:
    found = set()
    for card in CARDS.values():
        found.update(card["rules"])
        for option in card["options"]:
            found.update(option["extendSelect"] + option["ignore"])
            for codes in option["settings"].get("lint.per-file-ignores", {}).values():
                found.update(codes)
    return found


def test_every_selector_matches_a_rule():
    out = subprocess.run(
        [RUFF, "rule", "--all", "--output-format", "json"],
        capture_output=True,
        check=True,
        text=True,
    ).stdout
    codes = [rule["code"] for rule in json.loads(out)]
    unmatched = {s for s in selectors() if not any(c.startswith(s) for c in codes)}
    assert not unmatched


@pytest.mark.parametrize("name", PICKS)
def test_ruff_accepts_config(name: str, tmp_path: Path):
    config = tmp_path / "ruff.toml"
    config.write_text(build_config(CARDS, PICKS[name]))
    source = tmp_path / "example.py"
    source.write_text("import os\n\n\ndef main():\n    print(os.sep)\n")
    result = subprocess.run(
        [RUFF, "check", "--no-cache", "--config", str(config), str(source)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode in (0, 1), result.stderr
    assert "warning" not in result.stderr.lower(), result.stderr


def test_recommended_config_is_backend_ruff_toml():
    expected = (Path(__file__).parent.parent / "ruff.toml").read_text()
    assert build_config(CARDS, PICKS["recommended"]) == expected
