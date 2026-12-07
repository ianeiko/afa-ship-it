"""One experiment: does the real summary say anything false about Ruff's default?

Run on demand from backend/: `uv run python -m evals.summary_eval`.
Needs the dataset from `evals.summary_dataset`. Costs about 60 model calls.
"""

from langsmith import Client
from pydantic import BaseModel, Field

import settings  # noqa: F401  loads backend/.env
from agent import PROJECTS, chat_model
from assist import CARDS, build_summarizer
from evals.summary_dataset import NAME
from main import build_config

BY_ID = {c["id"]: c for c in CARDS}
DEFAULT = set(PROJECTS["default"])
summarize = build_summarizer()


def target(inputs: dict) -> dict:
    picks = inputs["picks"]
    return {"summary": summarize(picks, build_config(BY_ID, picks))}


def facts(picks: dict[str, str]) -> str:
    lines = []
    for card_id, option_id in picks.items():
        card = BY_ID[card_id]
        label = next(o["label"] for o in card["options"] if o["id"] == option_id)
        rules = ", ".join(
            f"{r} ({'on' if r in DEFAULT else 'off'} by default)" for r in card["rules"]
        )
        lines.append(f"- {card['question']} Picked: {label}. Rules: {rules or 'none'}")
    return "\n".join(lines)


class Verdict(BaseModel):
    false_sentence: str = Field(
        description="The summary's first sentence that is false about what Ruff"
        " does by default, word for word; empty if there is none"
    )


judge = chat_model(max_tokens=1000).with_structured_output(Verdict)


def ruff_default(inputs: dict, outputs: dict) -> dict:
    verdict: Verdict = judge.invoke(
        f"""You check one claim type only: what Ruff 0.17.6 does by default, with
no config. Facts, for every card the learner picked (a rule marked "on by
default" is one Ruff turns on with no config; "off" is one it does not):
{facts(inputs["picks"])}

Summary to check:
{outputs["summary"]}

Quote the first sentence of the summary that states something false about
Ruff's default (for example, that a rule marked on is off by default, or the
reverse). Judge only by the facts above. If no sentence does, return empty."""
    )
    wrong = verdict.false_sentence.strip()
    return {"key": "ruff_default", "score": 0 if wrong else 1, "comment": wrong}


def main() -> None:
    results = Client().evaluate(
        target,
        data=NAME,
        evaluators=[ruff_default],
        experiment_prefix="summary",
        num_repetitions=3,
        max_concurrency=4,
    )
    scores = [
        r.score
        for row in results
        for r in row["evaluation_results"]["results"]
        if r.key == "ruff_default"
    ]
    print(results.experiment_name)
    print(results.url)
    print(f"mean ruff_default: {sum(scores) / len(scores):.2f} over {len(scores)}")


if __name__ == "__main__":
    main()
