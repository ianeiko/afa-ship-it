"""The digest agent: a model with three tools that read TLDR AI."""

import datetime as dt
import logging
import threading
from collections.abc import Callable
from pathlib import Path

from langchain.agents import create_agent
from langchain.agents.middleware import wrap_tool_call
from langchain.tools import tool
from langchain_core.tracers.langchain import wait_for_all_tracers
from langchain_openai import ChatOpenAI

import settings
import tldr

PROMPT = Path(__file__).parent / "prompts" / "digest.md"
MAX_ISSUES = 5  # a digest covers at most five days
log = logging.getLogger("digest")


def chat_model() -> ChatOpenAI:
    return ChatOpenAI(
        model=settings.openrouter_model(),
        api_key=settings.openrouter_api_key(),
        base_url="https://openrouter.ai/api/v1",
        temperature=0,
        max_tokens=2000,
        extra_body={"reasoning": {"effort": "low"}},
    )


def make_tools(source, today: dt.date, fetched: dict[str, dict]) -> list:
    """The three tools, bound to one source, one day and one request."""
    asked: set[str] = set()
    lock = threading.Lock()  # the agent may run several calls at once

    @tool("today")
    def today_tool() -> str:
        """Today's date and weekday."""
        return f"{today.isoformat()} ({today.strftime('%A')})"

    @tool
    def list_issues() -> str:
        """The dates of the most recent published TLDR AI issues, newest first."""
        dates = [d for d in source.dates() if d <= today.isoformat()][:10]
        if not dates:
            return "tldr.tech could not be reached."
        return "\n".join(f"{d} ({tldr.weekday(d)})" for d in dates)

    @tool
    def fetch_issue(date: str) -> str:
        """Every item in the TLDR AI issue for one date (YYYY-MM-DD)."""
        date = date.strip()
        try:
            day = dt.date.fromisoformat(date)
        except ValueError:
            return f"{date!r} is not a date. Use YYYY-MM-DD."
        if day > today:
            return f"No issue for {date}: that is in the future."
        with lock:
            over = date not in asked and len(asked) == MAX_ISSUES
            if not over:
                asked.add(date)
        if over:
            return (
                f"Limit reached: a digest covers at most {MAX_ISSUES} days. "
                "Write it from the issues you have and say the range was cut."
            )
        issue, why = source.issue(date)
        if issue is None:
            return f"No issue for {date} ({day.strftime('%A')}): {why}."
        fetched[date] = issue
        return tldr.render(issue)

    return [today_tool, list_issues, fetch_issue]


@wrap_tool_call
def log_tool_call(request, handler):
    """One log line per tool call: the trace `/verify` reads."""
    result = handler(request)
    call = request.tool_call
    args = ", ".join(f"{k}={v!r}" for k, v in call["args"].items())
    first = str(result.content).splitlines()[0] if result.content else ""
    log.info("tool %s(%s) -> %s", call["name"], args, first[:80])
    return result


Digest = Callable[[str], dict]


def build_digester(model=None, source=None, today=None, middleware=()) -> Digest:
    """`today` is a fixed date or None for the real one, read per request.

    `middleware` wraps each tool call inside the log; `evals.py` replays one."""
    llm = model or chat_model()
    source = source or tldr.Live()

    def digest(request: str) -> dict:
        fetched: dict[str, dict] = {}
        day = today or dt.date.today()
        log.info("digest %r", request)
        agent = create_agent(
            llm,
            make_tools(source, day, fetched),
            system_prompt=PROMPT.read_text(),
            middleware=[log_tool_call, *middleware],
        )
        try:
            result = agent.invoke({"messages": [{"role": "user", "content": request}]})
        finally:
            wait_for_all_tracers()  # a serverless function may stop once it returns
        issues = [
            {"date": d, "url": fetched[d]["url"]} for d in sorted(fetched, reverse=True)
        ]
        return {
            "digest": result["messages"][-1].text.strip(),
            "issues": issues,
            "messages": result["messages"],
        }

    return digest
