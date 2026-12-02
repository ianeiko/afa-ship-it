"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { CodeBlock } from "@/components/ai-elements/code-block";

type Option = { id: string; label: string; code: string };
type LintCard = { id: string; question: string; options: Option[]; recommended: string; reason: string };
type Explanation = { explanation: string; rules: string[] };

const post = (path: string, body: unknown) =>
  fetch(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) })
    .then((r) => r.json());

export default function Home() {
  const [card, setCard] = useState<LintCard | null>(null);
  const [picked, setPicked] = useState<string | null>(null);
  const [config, setConfig] = useState("");
  const [explained, setExplained] = useState<Explanation | null>(null);

  useEffect(() => {
    fetch("/api/cards").then((r) => r.json()).then((d) => setCard(d.cards[0]));
    post("/api/config", { picks: {} }).then((d) => setConfig(d.config));
  }, []);

  async function pick(optionId: string) {
    if (!card) return;
    setPicked(optionId);
    const d = await post("/api/config", { picks: { [card.id]: optionId } });
    setConfig(d.config);
  }

  async function dontKnow() {
    if (card) setExplained(await post("/api/explain", { cardId: card.id }));
  }

  const shown = card?.options.find((o) => o.id === (picked ?? card.recommended));

  return (
    <main className="mx-auto w-full max-w-6xl px-6 py-10">
      <header className="mb-8 space-y-1">
        <h1 className="text-3xl font-semibold tracking-tight">Lint Picker</h1>
        <p className="text-muted-foreground">
          One decision at a time, a ready ruff.toml at the end.
        </p>
      </header>
      <div className="grid gap-6 md:grid-cols-2">
        {card && shown && (
          <Card>
            <CardHeader>
              <CardTitle>{card.question}</CardTitle>
              <CardDescription>{card.reason}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {card.options.map((o) => (
                  <Button key={o.id} variant={o.id === picked ? "default" : "outline"} onClick={() => pick(o.id)}>
                    {o.label}
                    {o.id === card.recommended && <Badge variant="secondary">Recommended</Badge>}
                  </Button>
                ))}
              </div>
              <CodeBlock key={shown.code} code={shown.code} language="python" />
              {explained && (
                <div className="space-y-2">
                  <p>{explained.explanation}</p>
                  <div className="flex gap-2">
                    {explained.rules.map((r) => <Badge key={r} variant="outline">{r}</Badge>)}
                  </div>
                </div>
              )}
            </CardContent>
            <CardFooter>
              <Button variant="outline" onClick={dontKnow}>I don&apos;t know</Button>
            </CardFooter>
          </Card>
        )}
        <section className="min-w-0 space-y-2">
          <h2 className="font-medium">ruff.toml</h2>
          {config && (
            <CodeBlock key={config} code={config} language="toml" className="[&_pre]:whitespace-pre-wrap [&_pre]:break-all" />
          )}
        </section>
      </div>
    </main>
  );
}
