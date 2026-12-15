"""The app with no key and no cost: saved issues, a fixed day, the store in
memory, and a stand-in model that calls the real tools.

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
TODAY = dt.date(2026, 12, 8)  # the day after the newest saved issue
ITEM = re.compile(r"\] story \|.*\n\s+Title: (.*)\n\s+Link: (.*)\n\s+Blurb: (.*)")


class StandIn(BaseChatModel):
    """Asks for today and the issue named in the request, then lists six stories."""

    @property
    def _llm_type(self) -> str:
        return "stand-in"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        results = [m.content for m in messages if m.type == "tool"]
        if not results:
            date = messages[-1].content.split()[-1]
            calls = [
                {"name": "today", "args": {}, "id": "t", "type": "tool_call"},
                {"name": "fetch_issue", "args": {"date": date}, "id": "f"},
            ]
            reply = AIMessage("", tool_calls=calls)
        else:
            items = ITEM.findall(results[-1])[:6]
            lines = [
                f"- **[{t}]({u})**: {b.split('. ')[0].rstrip('.')}."
                for t, u, b in items
            ]
            reply = AIMessage("\n".join(lines) or "No stories in this issue.")
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def bind_tools(self, tools, **kwargs):
        return self


shelf = store.Memory()
for saved in sorted(Path(os.environ.get("OFFLINE_DIGESTS") or "-").glob("*.md")):
    url = f"{tldr.BASE}/{saved.stem}"
    shelf.put(
        saved.stem,
        {"digest": saved.read_text(), "issues": [{"date": saved.stem, "url": url}]},
    )
app = create_app(
    build_digester(StandIn(), source=SAVED, today=TODAY), source=SAVED, shelf=shelf
)
