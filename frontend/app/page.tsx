"use client";

import { useSyncExternalStore } from "react";

import { Chat } from "@/components/chat";

// The chat id lives in the browser. The conversation lives on the server,
// stored under this id, so a reload shows it again.
const KEY = "helpdesk-chat-id";
const listeners = new Set<() => void>();

function readChatId(): string {
  let id = localStorage.getItem(KEY);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(KEY, id);
  }
  return id;
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function startNewChat() {
  localStorage.removeItem(KEY);
  listeners.forEach((listener) => listener());
}

export default function Home() {
  const chatId = useSyncExternalStore(subscribe, readChatId, () => null);
  if (!chatId) return null;
  return <Chat key={chatId} chatId={chatId} onNewChat={startNewChat} />;
}
