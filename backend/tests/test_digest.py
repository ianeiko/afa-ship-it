"""The digest route, with saved issues, a scripted model and a fixed day."""

import datetime as dt
from pathlib import Path

from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

import tldr
from digest import build_digester
from main import create_app
from tests.scripted_model import ScriptedModel

SAVED = tldr.Saved(Path(__file__).parent / "issues")
TUESDAY = dt.date(2026, 12, 8)  # its issue is not out yet


def call(name: str, args: dict, id: str) -> dict:
    return {"name": name, "args": args, "id": id, "type": "tool_call"}


def tools(*calls: dict) -> AIMessage:
    return AIMessage("", tool_calls=list(calls))


def client_for(*replies: AIMessage) -> tuple[TestClient, ScriptedModel]:
    model = ScriptedModel(replies=list(replies))
    digester = build_digester(model, source=SAVED, today=TUESDAY)
    return TestClient(create_app(digester)), model


def tool_results(model: ScriptedModel) -> list[str]:
    return [m.content for m in model.seen if m.type == "tool"]


def test_since_monday_fetches_monday_and_today():
    client, model = client_for(
        tools(call("today", {}, "t")),
        tools(
            call("fetch_issue", {"date": "2026-12-07"}, "a"),
            call("fetch_issue", {"date": "2026-12-08"}, "b"),
        ),
        AIMessage("**A digest**"),
    )
    body = client.post("/api/digest", json={"request": "Since Monday"}).json()
    assert body == {
        "digest": "**A digest**",
        "issues": [{"date": "2026-12-07", "url": "https://tldr.tech/ai/2026-12-07"}],
    }
    today, monday, tuesday = tool_results(model)
    assert today == "2026-12-08 (Tuesday)"
    assert monday.startswith("TLDR AI 2026-12-07 (Monday)")
    assert "SPONSOR, an ad" in monday
    assert tuesday.startswith("No issue for 2026-12-08 (Tuesday): not published")


def test_latest_lists_the_issues():
    client, model = client_for(tools(call("list_issues", {}, "l")), AIMessage("ok"))
    client.post("/api/digest", json={"request": "Latest"})
    assert tool_results(model)[0].splitlines()[0] == "2026-12-07 (Monday)"


def test_a_digest_covers_at_most_five_days():
    days = [f"2026-12-0{d}" for d in range(1, 7)]
    one_by_one = [tools(call("fetch_issue", {"date": d}, d)) for d in days]
    client, model = client_for(*one_by_one, AIMessage("ok"))
    body = client.post("/api/digest", json={"request": "Last week"}).json()
    *_, sixth = tool_results(model)
    assert sixth.startswith("Limit reached")
    assert [i["date"] for i in body["issues"]] == [
        "2026-12-04",
        "2026-12-03",
        "2026-12-02",
        "2026-12-01",
    ]  # the 5th is a Saturday


def test_the_future_has_no_issue():
    client, model = client_for(
        tools(call("fetch_issue", {"date": "2026-12-09"}, "f")), AIMessage("ok")
    )
    client.post("/api/digest", json={"request": "Tomorrow"})
    assert tool_results(model) == ["No issue for 2026-12-09: that is in the future."]


def test_no_key_is_a_503_that_names_the_variable(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    response = TestClient(create_app()).post("/api/digest", json={"request": "Latest"})
    assert response.status_code == 503
    assert "OPENROUTER_API_KEY" in response.json()["detail"]


def test_an_empty_request_is_refused():
    client, _ = client_for()
    assert client.post("/api/digest", json={"request": ""}).status_code == 422
