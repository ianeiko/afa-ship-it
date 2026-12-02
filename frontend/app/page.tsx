"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { CodeBlock, CodeBlockCopyButton } from "@/components/ai-elements/code-block";

type Option = { id: string; label: string; code: string };
type UsedBy = { count: number; of: number; examples: string[] };
type LintCard = {
  id: string; question: string; options: Option[]; recommended: string; reason: string;
  rules: string[]; stricter: string; usedBy: UsedBy;
};
type Explanation = { explanation: string; rules: string[] };

const post = (path: string, body: unknown) =>
  fetch(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) })
    .then((r) => r.json());

export default function Home() {
  const [cards, setCards] = useState<LintCard[]>([]);
  const [index, setIndex] = useState(0);
  const [picks, setPicks] = useState<Record<string, string>>({});
  const [config, setConfig] = useState("");
  const [explained, setExplained] = useState<Explanation | null>(null);

  useEffect(() => {
    fetch("/api/cards").then((r) => r.json()).then((d) => setCards(d.cards));
    post("/api/config", { picks: {} }).then((d) => setConfig(d.config));
  }, []);

  const card: LintCard | undefined = cards[index];
  const picked = card && picks[card.id];
  const done = cards.length > 0 && index === cards.length;

  async function update(next: Record<string, string>) {
    setPicks(next);
    const d = await post("/api/config", { picks: next });
    setConfig(d.config);
  }

  function go(to: number) {
    setIndex(to);
    setExplained(null);
  }

  function takeRecommended() {
    update(Object.fromEntries(cards.map((c) => [c.id, picks[c.id] ?? c.recommended])));
    go(cards.length);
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
        {done && (
          <div className="flex items-center gap-4 md:col-span-2">
            <p>Done: all {cards.length} cards picked. Go back to change any, or copy the config.</p>
            <Button variant="outline" onClick={() => go(index - 1)}>Back</Button>
          </div>
        )}
        {card && shown && (
          <Card>
            <CardHeader>
              <CardDescription>{index + 1} of {cards.length}</CardDescription>
              <CardTitle>{card.question}</CardTitle>
              <CardDescription>{card.reason}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {card.options.map((o) => (
                  <div key={o.id} className="space-y-1">
                    <Button variant={o.id === picked ? "default" : "outline"} onClick={() => update({ ...picks, [card.id]: o.id })}>
                      {o.label}
                      {o.id === card.recommended && <Badge variant="secondary">Recommended</Badge>}
                    </Button>
                    {o.id === card.stricter && (
                      <p className="text-sm text-muted-foreground">
                        {card.usedBy.count} of {card.usedBy.of} projects choose this
                        {card.usedBy.examples.length > 0 && `, including ${card.usedBy.examples.join(", ")}`}
                      </p>
                    )}
                  </div>
                ))}
              </div>
              <div className="flex flex-wrap gap-2">
                {card.rules.map((r) => <Badge key={r} variant="outline">{r}</Badge>)}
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
            <CardFooter className="flex flex-wrap gap-2">
              <Button variant="outline" disabled={index === 0} onClick={() => go(index - 1)}>Back</Button>
              <Button disabled={!picked} onClick={() => go(index + 1)}>Next</Button>
              <Button variant="outline" onClick={dontKnow}>I don&apos;t know</Button>
              <Button variant="ghost" onClick={takeRecommended}>Take the recommended for the rest</Button>
            </CardFooter>
          </Card>
        )}
        <section className="min-w-0 space-y-2">
          <h2 className="font-medium">ruff.toml</h2>
          {config && (
            <CodeBlock key={config} code={config} language="toml" className="[&_pre]:whitespace-pre-wrap [&_pre]:break-all">
              <CodeBlockCopyButton aria-label="Copy" />
            </CodeBlock>
          )}
        </section>
      </div>
    </main>
  );
}
