import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from agent import explain

DATA = Path(__file__).parent / "data"


class ConfigRequest(BaseModel):
    picks: dict[str, str] = {}


class ExplainRequest(BaseModel):
    cardId: str
    question: str | None = None


def build_config(cards: dict[str, dict], picks: dict[str, str]) -> str:
    select: set[str] = set()
    ignore: set[str] = set()
    for card_id, option_id in picks.items():
        card = cards.get(card_id)
        option = (
            next((o for o in card["options"] if o["id"] == option_id), None)
            if card
            else None
        )
        if option is None:
            raise HTTPException(404, f"Unknown card or option: {card_id}={option_id}")
        select.update(option["extendSelect"])
        ignore.update(option["ignore"])
    lines = ["# ruff.toml from Lint Picker", "", "[lint]"]
    if select:
        lines.append(f"extend-select = {json.dumps(sorted(select))}")
    if ignore:
        lines.append(f"ignore = {json.dumps(sorted(ignore))}")
    return "\n".join(lines) + "\n"


def create_app() -> FastAPI:
    app = FastAPI(title="Lint Picker")
    cards = json.loads((DATA / "cards.json").read_text())["cards"]
    by_id = {card["id"]: card for card in cards}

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
        return explain(card, body.question)

    return app


app = create_app()
