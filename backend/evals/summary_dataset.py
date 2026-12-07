"""Create (or replace) the LangSmith dataset `lint-picker-summaries`.

Run on demand from backend/: `uv run python -m evals.summary_dataset`.
"""

import random

from langsmith import Client

import settings  # noqa: F401  loads backend/.env (LANGSMITH_API_KEY)
from assist import CARDS

NAME = "lint-picker-summaries"
FAILING_TRACE = "01a23790-a315-77f2-9615-38c02a797635"


def default_option(card: dict) -> str | None:
    """The option that changes nothing, so keeps Ruff's default, if there is one."""
    for option in card["options"]:
        if not (option["extendSelect"] or option["ignore"] or option["settings"]):
            return option["id"]
    return None


def keeps_default(rng: random.Random) -> dict[str, str]:
    """Most cards keep Ruff's default; a few go the other way."""
    picks = {}
    for card in CARDS:
        ids = [o["id"] for o in card["options"]]
        keep = default_option(card)
        if keep is None or rng.random() < 0.2:
            keep = rng.choice(ids)
        picks[card["id"]] = keep
    return picks


def main() -> None:
    client = Client()
    if client.has_dataset(dataset_name=NAME):
        client.delete_dataset(dataset_name=NAME)
    dataset = client.create_dataset(NAME, description="Pick sets for the summary")
    rng = random.Random(9)
    examples = [
        {
            "inputs": {"picks": {c["id"]: c["recommended"] for c in CARDS}},
            "metadata": {"source_trace": FAILING_TRACE},
        },
        *({"inputs": {"picks": keeps_default(rng)}} for _ in range(9)),
    ]
    client.create_examples(dataset_id=dataset.id, examples=examples)
    print(f"{NAME}: {len(examples)} examples")


if __name__ == "__main__":
    main()
