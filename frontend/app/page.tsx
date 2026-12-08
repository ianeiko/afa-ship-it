"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardFooter } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Loader } from "@/components/ai-elements/loader";
import { MessageResponse } from "@/components/ai-elements/message";
import { Suggestion, Suggestions } from "@/components/ai-elements/suggestion";

const EXAMPLES = ["Latest", "Since Monday", "Last 3 days"];

type Issue = { date: string; url: string };

export default function Home() {
  const [request, setRequest] = useState("");
  const [digest, setDigest] = useState("");
  const [issues, setIssues] = useState<Issue[]>([]);
  const [error, setError] = useState("");
  const [waiting, setWaiting] = useState(false);

  async function ask(text: string) {
    if (!text.trim() || waiting) return;
    setRequest(text);
    setWaiting(true);
    setError("");
    setDigest("");
    try {
      const r = await fetch("/api/digest", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ request: text.trim() }),
      });
      const d = await r.json();
      if (!r.ok) throw new Error(typeof d.detail === "string" ? d.detail : "No digest this time.");
      setDigest(d.digest);
      setIssues(d.issues);
    } catch (e) {
      setError(e instanceof Error ? e.message : "No digest this time.");
    } finally {
      setWaiting(false);
    }
  }

  return (
    <main className="mx-auto w-full max-w-2xl px-6 py-10">
      <header className="mb-8 space-y-1">
        <h1 className="text-3xl font-semibold tracking-tight">TLDR AI digest</h1>
        <p className="text-muted-foreground">The AI newsletter in a one-minute read.</p>
      </header>
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          ask(request);
        }}
      >
        <Textarea
          value={request}
          maxLength={200}
          placeholder="Which days? For example: since Monday"
          onChange={(e) => setRequest(e.target.value)}
        />
        <div className="flex items-center justify-between gap-3">
          <Suggestions>
            {EXAMPLES.map((s) => (
              <Suggestion key={s} suggestion={s} disabled={waiting} onClick={ask} />
            ))}
          </Suggestions>
          <Button type="submit" disabled={waiting || !request.trim()}>
            Digest
          </Button>
        </div>
      </form>
      {waiting && <Loader className="mt-8" />}
      {error && <p className="mt-8 text-destructive">{error}</p>}
      {digest && (
        <Card className="mt-8">
          <CardContent>
            <MessageResponse>{digest}</MessageResponse>
          </CardContent>
          {issues.length > 0 && (
            <CardFooter className="text-sm text-muted-foreground">
              From {issues.length} {issues.length === 1 ? "issue" : "issues"} of TLDR AI.
            </CardFooter>
          )}
        </Card>
      )}
    </main>
  );
}
