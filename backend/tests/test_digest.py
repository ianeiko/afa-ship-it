"""The digest agent, with saved issues, a scripted model and a fixed day."""

import datetime as dt
from pathlib import Path

from langchain_core.messages import AIMessage

import tldr
from digest import Digest, build_digester
from tests.scripted_model import ScriptedModel

SAVED = tldr.Saved(Path(__file__).parent / "issues")
TUESDAY = dt.date(2026, 12, 8)  # its issue is not out yet


def call(name: str, args: dict, id: str) -> dict:
    return {"name": name, "args": args, "id": id, "type": "tool_call"}


def tools(*calls: dict) -> AIMessage:
    return AIMessage("", tool_calls=list(calls))


def digester_for(*replies: AIMessage) -> tuple[Digest, ScriptedModel]:
    model = ScriptedModel(replies=list(replies))
    return build_digester(model, source=SAVED, today=TUESDAY), model


def tool_results(model: ScriptedModel) -> list[str]:
    return [m.content for m in model.seen if m.type == "tool"]


def test_since_monday_fetches_monday_and_today():
    digest, model = digester_for(
        tools(call("today", {}, "t")),
        tools(
            call("fetch_issue", {"date": "2026-12-07"}, "a"),
            call("fetch_issue", {"date": "2026-12-08"}, "b"),
        ),
        AIMessage("**A digest**"),
    )
    body = digest("Since Monday")
    assert {k: body[k] for k in ("digest", "issues")} == {
        "digest": "**A digest**",
        "issues": [{"date": "2026-12-07", "url": "https://tldr.tech/ai/2026-12-07"}],
    }
    today, monday, tuesday = tool_results(model)
    assert today == "2026-12-08 (Tuesday)"
    assert monday.startswith("TLDR AI 2026-12-07 (Monday)")
    assert "SPONSOR, an ad" in monday
    assert tuesday.startswith("No issue for 2026-12-08 (Tuesday): not published")


def test_latest_lists_the_issues():
    digest, model = digester_for(tools(call("list_issues", {}, "l")), AIMessage("ok"))
    digest("Latest")
    assert tool_results(model)[0].splitlines()[0] == "2026-12-07 (Monday)"


def test_a_digest_covers_at_most_five_days():
    days = [f"2026-12-0{d}" for d in range(1, 7)]
    one_by_one = [tools(call("fetch_issue", {"date": d}, d)) for d in days]
    digest, model = digester_for(*one_by_one, AIMessage("ok"))
    body = digest("Last week")
    *_, sixth = tool_results(model)
    assert sixth.startswith("Limit reached")
    assert [i["date"] for i in body["issues"]] == [
        "2026-12-04",
        "2026-12-03",
        "2026-12-02",
        "2026-12-01",
    ]  # the 5th is a Saturday


def test_the_future_has_no_issue():
    digest, model = digester_for(
        tools(call("fetch_issue", {"date": "2026-12-09"}, "f")), AIMessage("ok")
    )
    digest("Tomorrow")
    assert tool_results(model) == ["No issue for 2026-12-09: that is in the future."]
