"use client";

import { useEffect, useRef, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { CodeBlock, CodeBlockCopyButton } from "@/components/ai-elements/code-block";
import { Loader } from "@/components/ai-elements/loader";
import { Message, MessageContent, MessageResponse } from "@/components/ai-elements/message";
import { Suggestion, Suggestions } from "@/components/ai-elements/suggestion";

type Option = { id: string; label: string; code: string };
type UsedBy = { count: number; of: number; examples: string[] };
type LintCard = {
  id: string; question: string; options: Option[]; recommended: string; reason: string;
  rules: string[]; stricter: string; usedBy: UsedBy;
};
type Suggested = { cardId: string; option: string; why: string };
type Turn = { role: "user" | "assistant"; content: string; rules?: string[]; followUps?: string[] };

const post = (path: string, body: unknown) =>
  fetch(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) })
    .then(async (r) => ({ ok: r.ok, ...(await r.json()) }));

export default function Home() {
  const [cards, setCards] = useState<LintCard[]>([]);
  const [index, setIndex] = useState(0);
  const [picks, setPicks] = useState<Record<string, string>>({});
  const [config, setConfig] = useState("");
  const [thread, setThread] = useState<Turn[]>([]);
  const [asking, setAsking] = useState(false);
  const [draft, setDraft] = useState("");
  const [started, setStarted] = useState(false);
  const [project, setProject] = useState("");
  const [suggested, setSuggested] = useState<Record<string, Suggested>>({});
  const [summary, setSummary] = useState("");
  const [waiting, setWaiting] = useState(false);
  const shownCard = useRef<string | undefined>(undefined);

  useEffect(() => {
    fetch("/api/cards").then((r) => r.json()).then((d) => { setCards(d.cards); shownCard.current = d.cards[0]?.id; });
    post("/api/config", { picks: {} }).then((d) => setConfig(d.config));
  }, []);

  const card: LintCard | undefined = cards[index];
  const picked = card && picks[card.id];
  const done = cards.length > 0 && index === cards.length;

  async function update(next: Record<string, string>) {
    setPicks(next);
    setSummary("");
    const d = await post("/api/config", { picks: next });
    setConfig(d.config);
  }

  function go(to: number) {
    setIndex(to);
    shownCard.current = cards[to]?.id;
    setThread([]);
  }

  function takeRecommended() {
    update(Object.fromEntries(cards.map((c) => [c.id, picks[c.id] ?? c.recommended])));
    go(cards.length);
  }

  async function ask(question?: string) {
    if (!card || asking) return;
    const asked: Turn[] = question ? [...thread, { role: "user", content: question }] : [];
    const history = thread.slice(-6).map(({ role, content }) => ({ role, content: content.slice(0, 2000) }));
    setThread(asked);
    setDraft("");
    setAsking(true);
    const d = await post("/api/explain", question ? { cardId: card.id, question, history } : { cardId: card.id });
    const reply: Turn = d.ok
      ? { role: "assistant", content: d.explanation, rules: d.rules, followUps: d.follow_ups }
      : { role: "assistant", content: typeof d.detail === "string" ? d.detail : "That question could not be asked." };
    setAsking(false);
    if (shownCard.current === card.id) setThread([...asked, reply]);
  }

  async function suggest() {
    setWaiting(true);
    const d = await post("/api/suggest", { description: project.trim() });
    setWaiting(false);
    if (!d.ok) return setSummary(typeof d.detail === "string" ? d.detail : "No suggestions this time.");
    if (d.refusal) return setSummary(d.refusal);
    setSuggested(Object.fromEntries(d.suggestions.map((x: Suggested) => [x.cardId, x])));
    setStarted(true);
  }

  async function explainConfig() {
    setWaiting(true);
    const d = await post("/api/summary", { picks });
    setWaiting(false);
    setSummary(d.ok ? d.summary : typeof d.detail === "string" ? d.detail : "No summary this time.");
  }

  const hint = card && suggested[card.id];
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
        {!started && cards.length > 0 && (
          <Card>
            <CardHeader>
              <CardTitle>Describe your project</CardTitle>
              <CardDescription>The model suggests a pick for every card. You still pick.</CardDescription>
            </CardHeader>
            <CardContent>
              <Textarea value={project} maxLength={1000} placeholder="Describe your project" onChange={(e) => setProject(e.target.value)} />
            </CardContent>
            <CardFooter className="flex gap-2">
              <Button disabled={!project.trim() || waiting} onClick={suggest}>Suggest picks</Button>
              <Button variant="outline" disabled={waiting} onClick={() => setStarted(true)}>Skip</Button>
              {waiting && <Loader />}
            </CardFooter>
          </Card>
        )}
        {done && (
          <div className="flex items-center gap-4 md:col-span-2">
            <p>Done: all {cards.length} cards picked. Go back to change any, or copy the config.</p>
            <Button variant="outline" onClick={() => go(index - 1)}>Back</Button>
            <Button disabled={waiting} onClick={explainConfig}>Explain my config</Button>
          </div>
        )}
        {started && card && shown && (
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
                      {o.id === hint?.option && <Badge variant="outline">Suggested for you</Badge>}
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
              {hint && <p className="text-sm">Suggested for you: {hint.why}</p>}
              <div className="flex flex-wrap gap-2">
                {card.rules.map((r) => <Badge key={r} variant="outline">{r}</Badge>)}
              </div>
              <CodeBlock key={shown.code} code={shown.code} language="python" />
              {thread.map((t, i) => (
                <Message key={i} from={t.role}>
                  <MessageContent>
                    <MessageResponse>{t.content}</MessageResponse>
                    {t.rules && t.rules.length > 0 && (
                      <div className="flex flex-wrap items-center gap-2 text-muted-foreground">
                        Looked up: {t.rules.map((r) => <Badge key={r} variant="outline">{r}</Badge>)}
                      </div>
                    )}
                  </MessageContent>
                </Message>
              ))}
              {asking && <Loader />}
              {thread.length > 0 && !asking && (
                <div className="space-y-2">
                  <Suggestions>
                    {thread.at(-1)?.followUps?.map((f) => <Suggestion key={f} suggestion={f} onClick={ask} />)}
                  </Suggestions>
                  <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); if (draft.trim()) ask(draft.trim()); }}>
                    <Textarea value={draft} maxLength={500} placeholder="Ask a follow-up" onChange={(e) => setDraft(e.target.value)} />
                    <Button type="submit" disabled={!draft.trim()}>Ask</Button>
                  </form>
                </div>
              )}
            </CardContent>
            <CardFooter className="flex flex-wrap gap-2">
              <Button variant="outline" disabled={index === 0} onClick={() => go(index - 1)}>Back</Button>
              <Button disabled={!picked} onClick={() => go(index + 1)}>Next</Button>
              <Button variant="outline" disabled={asking} onClick={() => ask()}>I don&apos;t know</Button>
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
          {waiting && done && <Loader />}
          {summary && (
            <Message from="assistant">
              <MessageContent><MessageResponse>{summary}</MessageResponse></MessageContent>
            </Message>
          )}
        </section>
      </div>
    </main>
  );
}
