"""The explainer: a model with two tools that read `data/`."""

import json
import os
from collections.abc import Callable
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_core.messages import AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel

load_dotenv(Path(__file__).parent / ".env")
DATA = Path(__file__).parent / "data"
RULES = {r["code"]: r for r in json.loads((DATA / "rules.json").read_text())["rules"]}
PROJECTS = json.loads((DATA / "projects.json").read_text())


def chat_model(max_tokens: int = 600) -> ChatOpenAI:
    return ChatOpenAI(
        model=os.environ.get("OPENROUTER_MODEL", "openai/gpt-6-luna"),
        api_key=os.environ["OPENROUTER_API_KEY"],
        base_url="https://openrouter.ai/api/v1",
        temperature=0,
        max_tokens=max_tokens,
        extra_body={"reasoning": {"effort": "low"}},
    )


@tool
def lookup_rule(code: str) -> str:
    """Ruff's own text for a rule code such as T201: its name, summary, explanation."""
    rule = RULES.get(code.strip().upper())
    if rule is None:
        return "unknown code"
    parts = [rule["name"], rule["summary"], rule.get("explanation", "")]
    return "\n\n".join(p for p in parts if p)


@tool
def who_uses(code: str) -> str:
    """How many of the surveyed projects turn a Ruff rule code on, and which."""
    code = code.strip().upper()
    if code in PROJECTS["default"]:
        return f"{code} is on by default: Ruff turns it on with no config."
    names = [PROJECTS["projects"][i]["name"] for i in PROJECTS["enabled"].get(code, [])]
    total = len(PROJECTS["projects"])
    return f"{len(names)} of {total} surveyed projects turn {code} on: {', '.join(names) or 'none'}."


class Answer(BaseModel):
    explanation: str
    follow_ups: list[str]


def system_prompt(card: dict) -> str:
    options = "\n\n".join(
        f"Option {o['id']} ({o['label']}):\n{o['code']}" for o in card["options"]
    )
    return f"""You help a learner decide one question about their Ruff config.

Card: {card["question"]}
{options}
Recommended: option {card["recommended"]}. Reason: {card["reason"]}
Rules: {", ".join(card["rules"])}

Before you answer, call lookup_rule for each of the card's rules; call who_uses
when it helps. Explain both options in plain words, grounded in what the tools
return. Write plain text, no Markdown headings. You may end with the option you
would pick and why, in one sentence; the learner picks, not you. Give two or
three short follow-up questions the learner might ask next."""


Explain = Callable[[dict, str | None, list[dict]], dict]


def build_explainer(model=None) -> Explain:
    llm = model or chat_model()

    def explain(card: dict, question: str | None, history: list[dict]) -> dict:
        agent = create_agent(
            llm,
            [lookup_rule, who_uses],
            system_prompt=system_prompt(card),
            response_format=Answer,
        )
        ask = question or "I don't know which to pick. Explain this card."
        result = agent.invoke(
            {"messages": [*history, {"role": "user", "content": ask}]}
        )
        answered = {
            m.tool_call_id for m in result["messages"] if isinstance(m, ToolMessage)
        }
        rules = [
            call["args"]["code"]
            for m in result["messages"]
            if isinstance(m, AIMessage)
            for call in m.tool_calls
            if call["name"] == "lookup_rule" and call["id"] in answered
        ]
        answer: Answer = result["structured_response"]
        return {
            "explanation": answer.explanation,
            "rules": list(dict.fromkeys(rules)),
            "follow_ups": answer.follow_ups[:3],
        }

    return explain
