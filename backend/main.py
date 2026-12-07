import json
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from langchain_core.tracers.langchain import wait_for_all_tracers
from pydantic import BaseModel, Field

import guardrail
import settings
from agent import build_explainer
from assist import build_suggester, build_summarizer

DATA = Path(__file__).parent / "data"


class ConfigRequest(BaseModel):
    picks: dict[str, str] = {}


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=2000)


class ExplainRequest(BaseModel):
    cardId: str
    question: str | None = Field(None, max_length=500)
    history: list[Turn] = Field([], max_length=6)


class SuggestRequest(BaseModel):
    description: str = Field(min_length=1, max_length=1000)


def build_config(cards: dict[str, dict], picks: dict[str, str]) -> str:
    for card_id, option_id in picks.items():
        options = cards[card_id]["options"] if card_id in cards else []
        if not any(o["id"] == option_id for o in options):
            raise HTTPException(404, f"Unknown card or option: {card_id}={option_id}")
    # Card order, not the order the picks arrived in.
    chosen = [
        next(o for o in card["options"] if o["id"] == picks[card["id"]])
        for card in cards.values()
        if card["id"] in picks
    ]
    select = [s for o in chosen for s in o["extendSelect"]]
    ignore = [s for o in chosen for s in o["ignore"]]
    tables: dict[str, dict] = {"": {}, "lint": {}}
    if select:
        tables["lint"]["extend-select"] = list(dict.fromkeys(select))
    if ignore:
        tables["lint"]["ignore"] = list(dict.fromkeys(ignore))
    for option in chosen:
        for key, value in option["settings"].items():
            if isinstance(value, dict):
                tables.setdefault(key, {}).update(value)
            else:
                table, _, name = key.rpartition(".")
                tables.setdefault(table, {})[name] = value
    lines = ["# ruff.toml from Lint Picker"]
    for table, values in tables.items():
        if not values:
            continue
        lines += ["", f"[{table}]"] if table else [""]
        lines += [f"{_key(k)} = {json.dumps(v)}" for k, v in values.items()]
    return "\n".join(lines) + "\n"


def _key(key: str) -> str:
    """A bare TOML key when it can be one, else a quoted one."""
    bare = key.replace("-", "").replace("_", "").isalnum()
    return key if bare else json.dumps(key)


def create_app(explainer=None, suggester=None, summarizer=None) -> FastAPI:
    app = FastAPI(title="Lint Picker")
    given = {"explain": explainer, "suggest": suggester, "summary": summarizer}
    builders = {
        "explain": build_explainer,
        "suggest": build_suggester,
        "summary": build_summarizer,
    }
    cards = json.loads((DATA / "cards.json").read_text())["cards"]
    by_id = {card["id"]: card for card in cards}

    @app.get("/api/health")
    def get_health() -> dict:
        return {"ok": True, "version": settings.version()}

    @app.get("/api/cards")
    def get_cards() -> dict:
        return {"cards": cards}

    @app.post("/api/config")
    def post_config(body: ConfigRequest) -> dict:
        return {"config": build_config(by_id, body.picks)}

    @app.post("/api/explain")
    def post_explain(body: ExplainRequest) -> dict:
        card = by_id.get(body.cardId)
        if card is None:
            raise HTTPException(404, f"Unknown card: {body.cardId}")
        if refusal := guardrail.check(body.question):
            return {"explanation": refusal, "rules": [], "follow_ups": []}
        history = [turn.model_dump() for turn in body.history]
        return model("explain")(card, body.question, history)

    @app.post("/api/suggest")
    def post_suggest(body: SuggestRequest) -> dict:
        if refusal := guardrail.check(body.description):
            return {"suggestions": [], "refusal": refusal}
        return {"suggestions": model("suggest")(body.description)}

    @app.post("/api/summary")
    def post_summary(body: ConfigRequest) -> dict:
        for card_id, option_id in body.picks.items():
            if not any(
                o["id"] == option_id for o in by_id.get(card_id, {}).get("options", [])
            ):
                raise HTTPException(
                    422, f"Unknown card or option: {card_id}={option_id}"
                )
        config = build_config(by_id, body.picks)
        return {"summary": model("summary")(body.picks, config)}

    def model(name: str) -> Callable:
        """The given model for a route, else one built on first use."""
        if given[name] is None:
            try:
                given[name] = builders[name]()
            except settings.MissingSetting as error:
                raise HTTPException(503, f"/api/{name}: {error}") from error
        run = given[name]

        def call(*args):
            try:
                return run(*args)
            finally:
                # On Vercel the function freezes after the response; send traces now.
                wait_for_all_tracers()

        return call

    return app


app = create_app()
