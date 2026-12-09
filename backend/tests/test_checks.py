"""The code checks on stored digests, and a replay of frozen tool outputs."""

import datetime as dt
from pathlib import Path

from langchain_core.messages import AIMessage

import checks
from digest import build_digester
from evals import NoIssues, replay
from tests.scripted_model import ScriptedModel
from tests.test_digest import call, tool_results, tools

STORED = Path(__file__).parent / "digests"  # copied from production's table


def test_bare_urls_fail_and_markdown_links_pass():
    dec3 = (STORED / "2026-12-03.md").read_text()
    dec7 = (STORED / "2026-12-07.md").read_text()
    assert checks.markdown_links(dec3, "") == (
        "8 of 8 lines lack [text](url) or have a bare URL"
    )
    assert checks.markdown_links(dec7, "") == ""


def test_links_must_come_from_the_issue():
    digest = "- A story [link](https://a.example/x).\n"
    assert checks.links_from_the_issue(digest, "Link: https://a.example/x") == ""
    assert "a.example" in checks.links_from_the_issue(digest, "")


def test_replay_answers_with_the_frozen_output():
    model = ScriptedModel(
        replies=[
            tools(
                call("fetch_issue", {"date": "2026-12-03"}, "a"), call("today", {}, "b")
            ),
            AIMessage("ok"),
        ]
    )
    frozen = [
        {"name": "fetch_issue", "args": {"date": "2026-12-03"}, "output": "Saved"}
    ]
    digester = build_digester(
        model, NoIssues(), dt.date(2026, 12, 8), middleware=[replay(frozen)]
    )
    digester("The TLDR AI issue of 2026-12-03")
    assert tool_results(model) == ["Saved", "2026-12-08 (Tuesday)"]
