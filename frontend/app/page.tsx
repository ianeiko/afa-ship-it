"use client";

import { useEffect, useState } from "react";
import Markdown from "react-markdown";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card";

type Issue = { date: string; url: string };
type Digest = { date: string; digest: string; issues: Issue[] };

// "2026-12-07" -> "Mon, Dec 7". Noon UTC keeps the day the same in every time zone.
function day(date: string) {
  return new Date(`${date}T12:00:00Z`).toLocaleDateString("en-US", {
    weekday: "short",
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

async function getJson<T>(url: string): Promise<T> {
  const r = await fetch(url);
  const body = await r.json().catch(() => null);
  if (!r.ok) throw new Error(typeof body?.detail === "string" ? body.detail : "No digest this time.");
  return body as T;
}

export default function Home() {
  const [dates, setDates] = useState<string[]>([]);
  const [shown, setShown] = useState<Digest | null>(null);
  const [error, setError] = useState("");
  const [waiting, setWaiting] = useState(true);

  async function open(date?: string) {
    setWaiting(true);
    setError("");
    try {
      setShown(await getJson<Digest>(date ? `/api/digest?date=${date}` : "/api/digest"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "No digest this time.");
    } finally {
      setWaiting(false);
    }
  }

  useEffect(() => {
    // The page opens on the latest issue; the day links come with it.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    open();
    getJson<{ dates: string[] }>("/api/issues")
      .then((d) => setDates(d.dates))
      .catch(() => setDates([]));
  }, []);

  return (
    <main className="mx-auto w-full max-w-xl px-4 py-8">
      <header className="mb-4 flex items-center justify-between gap-3 border-b pb-3">
        <h1 className="text-xl font-bold">TLDR AI digest</h1>
        <div className="flex items-center gap-2">
          <p className="text-sm text-muted-foreground">The AI newsletter in a one-minute read</p>
          <ThemeToggle />
        </div>
      </header>
      <nav aria-label="Issues" className="mb-4 flex flex-wrap gap-2">
        {dates.map((d) => (
          <Button
            key={d}
            size="sm"
            variant={shown?.date === d ? "default" : "outline"}
            aria-pressed={shown?.date === d}
            disabled={waiting}
            onClick={() => open(d)}
            className="rounded-full"
          >
            {day(d)}
          </Button>
        ))}
      </nav>
      {error && <p className="text-destructive">{error}</p>}
      {waiting && !error && (
        <p role="status" className="py-6 text-muted-foreground">
          Reading the issue…
        </p>
      )}
      {shown && !waiting && !error && (
        <Card>
          <CardHeader className="flex flex-row items-center gap-3">
            <div className="flex size-10 shrink-0 items-center justify-center rounded-full bg-primary font-bold text-primary-foreground">
              AI
            </div>
            <div className="leading-tight">
              <p className="font-bold">TLDR AI digest</p>
              <p className="text-sm text-muted-foreground">@tldr_ai · {day(shown.date)}</p>
            </div>
          </CardHeader>
          <CardContent className="digest space-y-3">
            <Markdown
              components={{
                a: (props) => <a {...props} target="_blank" rel="noopener noreferrer" />,
              }}
            >
              {shown.digest}
            </Markdown>
          </CardContent>
          {shown.issues.length > 0 && (
            <CardFooter className="text-sm text-muted-foreground">
              <a href={shown.issues[0].url} target="_blank" rel="noopener noreferrer">
                Read the full issue on tldr.tech
              </a>
            </CardFooter>
          )}
        </Card>
      )}
    </main>
  );
}
