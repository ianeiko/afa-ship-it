"""The agent: one model and one search tool, with memory."""

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import VectorStore
from langgraph.checkpoint.base import BaseCheckpointSaver

from helpdesk.knowledge import make_search_tool

SYSTEM_PROMPT = """You are the helpdesk for Brightside Studio staff.

Answer questions about company policy using the search_handbook tool. Search
before you answer. Base the answer only on the passages the tool returns and
name the source file, for example (remote-work.md).

If the handbook does not cover the question, say so and suggest asking the
People team. Do not guess. Keep answers short. Write plain text: the page
does not render Markdown."""


def build_agent(model: BaseChatModel, store: VectorStore, checkpointer: BaseCheckpointSaver):
    return create_agent(
        model,
        [make_search_tool(store)],
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )
