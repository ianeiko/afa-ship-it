"""Before the cards: suggest picks from a description. After: summarise the picks."""

import json
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, Field

from agent import PROJECTS, chat_model

CARDS = json.loads((Path(__file__).parent / "data/cards.json").read_text())["cards"]


class Pick(BaseModel):
    cardId: str
    option: str = Field(description="The option id, such as a or b, not its label")
    why: str


class Picks(BaseModel):
    suggestions: list[Pick]


def build_suggester(model=None) -> Callable[[str], list]:
    llm = (model or chat_model(max_tokens=3000)).with_structured_output(Picks)
    deck = "\n".join(
        f"{c['id']}: {c['question']} a={c['options'][0]['label']!r} "
        f"b={c['options'][1]['label']!r} recommended={c['recommended']} "
        f"stricter={c['stricter']} used_by={c['usedBy']['count']}/{c['usedBy']['of']}"
        for c in CARDS
    )
    valid = {(c["id"], o["id"]) for c in CARDS for o in c["options"]}

    def suggest(description: str) -> list:
        prompt = f"""A learner is choosing a Ruff config, one card at a time.
Their project: {description}

Cards (id: question, the two options, the recommended one, and how many
surveyed projects make the stricter choice):
{deck}

Suggest one option for every card, each with a one-line reason tied to the
project. Give the option by its id (a or b). Use the recommended option unless the project gives a reason not to.
The learner picks; you only suggest."""
        picks: Picks = llm.invoke(prompt)
        return [
            p.model_dump() for p in picks.suggestions if (p.cardId, p.option) in valid
        ]

    return suggest


def build_summarizer(model=None) -> Callable[[dict, str], str]:
    llm = model or chat_model(max_tokens=2000)
    by_id = {c["id"]: c for c in CARDS}
    default = set(PROJECTS["default"])

    def on_by_default(card: dict) -> str:
        rules = [r for r in card["rules"] if r in default]
        return ", ".join(rules) or "none"

    def summarize(picks: dict, config: str) -> str:
        lines = "\n".join(
            f"- {c['question']} Picked: "
            f"{next(o['label'] for o in c['options'] if o['id'] == picks[c['id']])}."
            f" Card note: {c['reason']}"
            f" Of its rules ({', '.join(c['rules']) or 'none'}), Ruff turns on by"
            f" default: {on_by_default(c)}."
            for c in by_id.values()
            if c["id"] in picks
        )
        prompt = f"""Explain this Ruff config to the learner who picked it.

Their picks:
{lines}

The config (it lists only changes from Ruff's default, so a rule with no
line in it may still be on: a pick with no line here is what Ruff does by
default, never a mismatch). Say what Ruff does by default only from the
"Ruff turns on by default" facts above, never from memory:
{config}
Write four to six plain sentences, no Markdown headings or lists, on what the
config enforces and why. End with a full sentence."""
        return llm.invoke(prompt).content

    return summarize
