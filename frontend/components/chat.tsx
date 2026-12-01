"use client";

import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport, getToolName, isToolUIPart, type UIMessage } from "ai";
import { SearchIcon } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Trace,
  TraceCollapsible,
  TraceCollapsibleContent,
  TraceCollapsibleTrigger,
  TraceDescription,
  TraceIcon,
  TraceLine,
  TraceTitle,
} from "@/components/ui/trace";

const EXAMPLES = [
  "How many days a week can I work from home?",
  "What is the home office budget?",
  "How do I claim a client lunch?",
];

export function Chat({ chatId, onNewChat }: { chatId: string; onNewChat: () => void }) {
  const [input, setInput] = useState("");

  // The server keeps the conversation, so each request carries only the
  // chat id and the new message.
  const transport = useMemo(
    () =>
      new DefaultChatTransport({
        api: "/api/chat",
        prepareSendMessagesRequest: ({ id, messages }) => ({
          body: { id, message: messages[messages.length - 1] },
        }),
      }),
    [],
  );
  const { messages, sendMessage, setMessages, status, error } = useChat({ id: chatId, transport });
  const busy = status === "submitted" || status === "streaming";
  // The model can think for seconds before the first word or tool call.
  const lastMessage = messages[messages.length - 1];
  const waiting = busy && (lastMessage?.role !== "assistant" || !hasContent(lastMessage));

  // After a reload, ask the server for the conversation so far.
  useEffect(() => {
    let cancelled = false;
    fetch(`/api/chat/${chatId}`)
      .then((response) => (response.ok ? response.json() : { messages: [] }))
      .then((data: { messages: UIMessage[] }) => {
        if (!cancelled && data.messages.length > 0) setMessages(data.messages);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [chatId, setMessages]);

  function send(text: string) {
    if (!text.trim() || busy) return;
    sendMessage({ text });
    setInput("");
  }

  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-6 px-4 py-8">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold">Handbook helpdesk</h1>
          <p className="text-sm text-muted-foreground">Answers from the Brightside Studio handbook.</p>
        </div>
        <Button variant="outline" onClick={onNewChat}>
          New chat
        </Button>
      </header>

      <section className="flex flex-1 flex-col gap-4" aria-live="polite">
        {messages.length === 0 && (
          <div className="flex flex-col items-start gap-2">
            {EXAMPLES.map((example) => (
              <Button key={example} variant="secondary" onClick={() => send(example)}>
                {example}
              </Button>
            ))}
          </div>
        )}
        {messages.map((message) => (
          <Message key={message.id} message={message} />
        ))}
        {waiting && <p className="text-sm text-muted-foreground">Thinking…</p>}
        {error && (
          <p role="alert" className="rounded-lg bg-destructive/10 px-3 py-2 text-sm text-destructive">
            The helpdesk could not answer. Try again in a moment.
          </p>
        )}
      </section>

      <form
        className="sticky bottom-4 flex gap-2 rounded-xl border bg-background p-2 shadow-sm"
        onSubmit={(event) => {
          event.preventDefault();
          send(input);
        }}
      >
        <input
          className="flex-1 bg-transparent px-2 text-sm outline-none"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Ask about remote work, expenses, time off or equipment"
          maxLength={2000}
          aria-label="Your question"
        />
        <Button type="submit" disabled={busy || !input.trim()}>
          Send
        </Button>
      </form>
    </main>
  );
}

function hasContent(message: UIMessage) {
  return message.parts.some(
    (part) => (part.type === "text" && part.text.length > 0) || isToolUIPart(part),
  );
}

function Message({ message }: { message: UIMessage }) {
  const fromUser = message.role === "user";
  return (
    <div className={fromUser ? "flex justify-end" : "flex flex-col gap-2"}>
      {message.parts.map((part, index) => {
        if (part.type === "text") {
          return (
            <p
              key={index}
              className={
                fromUser
                  ? "max-w-[85%] rounded-2xl bg-primary px-3 py-2 text-sm whitespace-pre-wrap text-primary-foreground"
                  : "text-sm leading-relaxed whitespace-pre-wrap"
              }
            >
              {part.text}
            </p>
          );
        }
        if (isToolUIPart(part)) {
          const query = (part.input as { query?: string } | undefined)?.query;
          const done = part.state === "output-available";
          return (
            <Trace key={index}>
              <TraceCollapsible>
                <TraceCollapsibleTrigger>
                  <TraceLine
                    status={
                      part.state === "output-error" ? "error" : done ? undefined : "running"
                    }
                  >
                    <TraceIcon>
                      <SearchIcon />
                    </TraceIcon>
                    <TraceTitle className="shrink-0">
                      {getToolName(part) === "search_handbook"
                        ? done
                          ? "Searched the handbook"
                          : "Searching the handbook"
                        : getToolName(part)}
                    </TraceTitle>
                    {query && (
                      <TraceDescription className="min-w-0 shrink truncate">{query}</TraceDescription>
                    )}
                  </TraceLine>
                </TraceCollapsibleTrigger>
                <TraceCollapsibleContent>
                  <pre className="text-xs whitespace-pre-wrap">
                    {done ? String(part.output) : "Waiting for the result…"}
                  </pre>
                </TraceCollapsibleContent>
              </TraceCollapsible>
            </Trace>
          );
        }
        return null;
      })}
    </div>
  );
}
