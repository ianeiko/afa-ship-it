"""The app for `/verify`: no key, no network, no cost.

Saved issues, a fixed day, the store in memory, and a stand-in model that
calls the real tools and writes a digest from what `fetch_issue` returned.

    cd backend && uv run uvicorn tests.offline_app:app --port 8001

OFFLINE_DIGESTS=<folder> preloads the store with each <date>.md in it, so the
page shows a digest `evals.py` wrote (before and after screenshots).
"""

import datetime as dt
import os
import re
from pathlib import Path

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

import store
import tldr
from digest import build_digester
from main import create_app

os.environ["LANGSMITH_TRACING"] = "false"  # the stand-in sends no traces
SAVED = tldr.Saved(Path(__file__).parent / "issues")
DAY = dt.date(2026, 12, 8)  # a Tuesday; its issue is not out yet
STORY = re.compile(r"\] story \|.*\n\s+Title: (.*)\n\s+Link: (.*)\n\s+Blurb: (.*)")


class StandIn(BaseChatModel):
    """Asks for today and the requested issue, then summarises what came back."""

    @property
    def _llm_type(self) -> str:
        return "stand-in"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        results = [m.text for m in messages if m.type == "tool"]
        if not results:
            date = re.search(r"\d{4}-\d{2}-\d{2}", messages[-1].text)
            calls = [("today", {}), ("fetch_issue", {"date": date[0] if date else ""})]
            reply = AIMessage(
                "",
                tool_calls=[
                    {"name": n, "args": a, "id": n, "type": "tool_call"}
                    for n, a in calls
                ],
            )
        else:
            reply = AIMessage(digest_of(results[-1]))
        return ChatResult(generations=[ChatGeneration(message=reply)])


def digest_of(issue: str) -> str:
    if not issue.startswith("TLDR AI"):
        return f"**No digest.** {issue}"
    head = issue.splitlines()[0]
    stories = STORY.findall(issue)
    bullets = [f"- **{t}**: {b[:140]}… [link]({link})" for t, link, b in stories[:6]]
    more = ", ".join(f"[{t}]({link})" for t, link, _ in stories[6:8])
    return "\n".join(
        [
            f"**{head.partition(': ')[2]}**",
            "",
            f"Covers {head.split()[2]}. (Offline stand-in model.)",
            "",
            *bullets,
            "",
            f"**Worth a look:** {more or 'nothing else today.'}",
        ]
    )


shelf = store.Memory()
for saved in sorted(Path(os.environ.get("OFFLINE_DIGESTS") or "-").glob("*.md")):
    url = f"{tldr.BASE}/{saved.stem}"
    shelf.put(
        saved.stem,
        {"digest": saved.read_text(), "issues": [{"date": saved.stem, "url": url}]},
    )
app = create_app(
    build_digester(StandIn(), source=SAVED, today=DAY), source=SAVED, shelf=shelf
)
