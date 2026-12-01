"""Turn a LangGraph agent run into what the AI SDK's `useChat` reads.

`useChat` reads server-sent events in the format documented at
https://ai-sdk.dev/docs/ai-sdk-ui/stream-protocol. Vercel ships no Python
package for it, so this module is the whole bridge:

    agent.astream(..., stream_mode=["messages", "updates"])  ->  SSE lines

"messages" carries model tokens as they arrive. "updates" carries what each
graph node returned: finished tool calls, tool results, and any message a
node wrote without calling the model (a guardrail refusal, for example).
"""

import json
import uuid
from collections.abc import AsyncIterator, Sequence
from typing import Any

from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)

# The x-vercel header is what makes useChat accept the stream. `no-transform`
# and `x-accel-buffering` stop proxies from compressing or buffering it: with
# compression on, the answer arrives in one piece at the end.
UI_STREAM_HEADERS = {
    "content-type": "text/event-stream",
    "cache-control": "no-cache, no-transform",
    "connection": "keep-alive",
    "x-vercel-ai-ui-message-stream": "v1",
    "x-accel-buffering": "no",
}


def sse(part: dict[str, Any]) -> str:
    return f"data: {json.dumps(part, separators=(',', ':'))}\n\n"


def text_of(content: Any) -> str:
    """Model content is a string, or a list of blocks for some providers."""
    if isinstance(content, str):
        return content
    return "".join(
        block.get("text", "")
        for block in content
        if isinstance(block, dict) and block.get("type") == "text"
    )


def _new_tail(messages: Any) -> list[BaseMessage]:
    """What a node added. It may return the whole history; only the end is new:
    the trailing tool results, or one final AI message."""
    if not isinstance(messages, list):
        messages = [messages]
    tail: list[BaseMessage] = []
    for message in reversed(messages):
        if isinstance(message, ToolMessage):
            tail.insert(0, message)
            continue
        if not tail and isinstance(message, AIMessage):
            tail = [message]
        break
    return tail


async def to_ui_parts(stream: AsyncIterator[tuple[str, Any]]) -> AsyncIterator[dict[str, Any]]:
    """Yield UI message stream parts for one agent run."""
    yield {"type": "start", "messageId": f"msg_{uuid.uuid4().hex}"}

    streamed_ids: set[str] = set()  # model messages already sent token by token
    open_text: str | None = None  # id of the text part being written
    open_tools: dict[int, str] = {}  # tool call index -> toolCallId, this step
    in_step = False

    def close_text() -> list[dict[str, Any]]:
        nonlocal open_text
        if open_text is None:
            return []
        part, open_text = {"type": "text-end", "id": open_text}, None
        return [part]

    def close_step() -> list[dict[str, Any]]:
        nonlocal in_step
        parts = close_text()
        if in_step:
            parts.append({"type": "finish-step"})
            in_step = False
        open_tools.clear()
        return parts

    try:
        async for mode, payload in stream:
            if mode == "messages":
                chunk, _metadata = payload
                if not isinstance(chunk, AIMessageChunk):
                    continue
                if chunk.id:
                    streamed_ids.add(chunk.id)
                if not in_step:
                    in_step = True
                    yield {"type": "start-step"}

                text = text_of(chunk.content)
                if text:
                    if open_text is None:
                        open_text = f"txt_{uuid.uuid4().hex}"
                        yield {"type": "text-start", "id": open_text}
                    yield {"type": "text-delta", "id": open_text, "delta": text}

                for call in chunk.tool_call_chunks:
                    index = call.get("index") or 0
                    if call.get("id") and index not in open_tools:
                        for part in close_text():
                            yield part
                        open_tools[index] = call["id"]
                        yield {
                            "type": "tool-input-start",
                            "toolCallId": call["id"],
                            "toolName": call.get("name") or "tool",
                        }
                    if call.get("args") and index in open_tools:
                        yield {
                            "type": "tool-input-delta",
                            "toolCallId": open_tools[index],
                            "inputTextDelta": call["args"],
                        }

            elif mode == "updates":
                for update in (payload or {}).values():
                    for message in _new_tail((update or {}).get("messages") or []):
                        if isinstance(message, ToolMessage):
                            if message.status == "error":
                                yield {
                                    "type": "tool-output-error",
                                    "toolCallId": message.tool_call_id,
                                    "errorText": text_of(message.content),
                                }
                            else:
                                yield {
                                    "type": "tool-output-available",
                                    "toolCallId": message.tool_call_id,
                                    "output": text_of(message.content),
                                }
                        elif message.id in streamed_ids:
                            # The model call we streamed has finished.
                            for part in close_text():
                                yield part
                            for call in message.tool_calls:
                                yield {
                                    "type": "tool-input-available",
                                    "toolCallId": call["id"],
                                    "toolName": call["name"],
                                    "input": call["args"],
                                }
                            for part in close_step():
                                yield part
                        elif text_of(message.content):
                            # Written by a node, not streamed by the model.
                            for part in close_step():
                                yield part
                            text_id = f"txt_{uuid.uuid4().hex}"
                            yield {"type": "start-step"}
                            yield {"type": "text-start", "id": text_id}
                            yield {
                                "type": "text-delta",
                                "id": text_id,
                                "delta": text_of(message.content),
                            }
                            yield {"type": "text-end", "id": text_id}
                            yield {"type": "finish-step"}
    except Exception as error:
        for part in close_step():
            yield part
        yield {"type": "error", "errorText": f"{type(error).__name__}: {error}"}
        return

    for part in close_step():
        yield part
    yield {"type": "finish"}


async def to_sse(stream: AsyncIterator[tuple[str, Any]]) -> AsyncIterator[str]:
    async for part in to_ui_parts(stream):
        yield sse(part)
    yield "data: [DONE]\n\n"


def to_ui_messages(messages: Sequence[BaseMessage]) -> list[dict[str, Any]]:
    """Stored conversation -> the messages `useChat` shows after a reload."""
    ui: list[dict[str, Any]] = []
    for message in messages:
        text = text_of(message.content)
        if isinstance(message, HumanMessage):
            ui.append({"id": message.id, "role": "user", "parts": [{"type": "text", "text": text}]})
        elif isinstance(message, AIMessage):
            if not ui or ui[-1]["role"] != "assistant":
                ui.append({"id": message.id, "role": "assistant", "parts": []})
            parts = ui[-1]["parts"]
            if text:
                parts.append({"type": "text", "text": text, "state": "done"})
            for call in message.tool_calls:
                parts.append(
                    {
                        "type": f"tool-{call['name']}",
                        "toolCallId": call["id"],
                        "state": "input-available",
                        "input": call["args"],
                    }
                )
        elif isinstance(message, ToolMessage) and ui:
            for part in ui[-1]["parts"]:
                if part.get("toolCallId") == message.tool_call_id:
                    part.update(state="output-available", output=text)
    return ui
