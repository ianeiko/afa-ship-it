"""The prototype API. Run it with: uv run uvicorn main:app --reload"""

import os
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel

from helpdesk.agent import build_agent
from helpdesk.knowledge import load_chunks
from helpdesk.ui_stream import UI_STREAM_HEADERS, to_sse, to_ui_messages

load_dotenv()

# Every model call goes through OpenRouter's OpenAI-compatible API.
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
OPENROUTER_API_KEY = os.environ["OPENROUTER_API_KEY"]

model = ChatOpenAI(
    model="openai/gpt-6-luna",
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
    temperature=0,
)
embeddings = OpenAIEmbeddings(
    model="openai/text-embedding-3-small",
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
    # Send text, not token arrays: OpenRouter is not OpenAI's own endpoint.
    check_embedding_ctx_length=False,
)

# Everything lives in this one process. The handbook is embedded again on
# every start, and conversations are gone when the server stops.
store = InMemoryVectorStore(embeddings)
store.add_documents(load_chunks())
agent = build_agent(model, store, InMemorySaver())

app = FastAPI(title="Handbook helpdesk")


class ChatRequest(BaseModel):
    """What the page sends: the chat id and the new message.

    The server keeps the conversation, so the browser does not resend it.
    """

    id: str
    message: dict[str, Any]


@app.post("/api/chat")
async def chat(body: ChatRequest):
    text = "".join(
        part.get("text", "") for part in body.message.get("parts", []) if part.get("type") == "text"
    )
    stream = agent.astream(
        {"messages": [{"role": "user", "content": text}]},
        {"configurable": {"thread_id": body.id}},
        stream_mode=["messages", "updates"],
    )
    return StreamingResponse(to_sse(stream), headers=UI_STREAM_HEADERS)


@app.get("/api/chat/{chat_id}")
async def history(chat_id: str):
    state = await agent.aget_state({"configurable": {"thread_id": chat_id}})
    return {"messages": to_ui_messages(state.values.get("messages", []))}
