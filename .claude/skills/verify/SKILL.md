---
name: verify
description: Check the TLDR AI digest before saying "done". Run the offline checks, inspect the page and tool trace, and give a fixed report. Pass an optional change to check on the page.
---

# /verify

This project skill overrides Claude Code's bundled `/verify`. Work offline
from the repo root. Report failures without fixing them. Continue every
independent check. Explain blocked checks.

## 1. Static checks

Follow the setup in [run-tldr-digest](../run-tldr-digest/SKILL.md) if needed.
Run each line separately and keep the result of each command.

```bash
(cd backend && uv run ruff check .)
(cd backend && uv run ruff format --check .)
(cd backend && uv run pytest -q)
(cd frontend && npm run lint)
(cd frontend && NEXT_DIST_DIR=.next-verify npm run typecheck)
```

## 2. One offline run

If another run owns this checkout's offline servers, report the conflict and
leave them alone. Otherwise use `run-tldr-digest` to run `scripts/servers.sh up`
once, record `PAGE_URL` and `API_URL`, and go to cleanup if startup fails.

1. Run `(. .verify/urls && cd frontend && PAGE_URL="$PAGE_URL" npm run check)`.
   Record the test results and whether this run saved `.verify/playwright/digest.png`.
2. Even if the tests fail, use Playwright MCP to open `PAGE_URL`. Wait for
   `@tldr_ai · Mon, Dec 7`, snapshot, click the third Issues button and wait
   for `@tldr_ai · Thu, Dec 3`. Check the pressed button and digest changed.
   Save a full-page screenshot to `.verify/playwright/verify-2026-12-03.png`.
3. Run this probe with `browser_evaluate` on the new issue:

```js
() => {
  const items = document.querySelectorAll(".digest li");
  const marker = items.length ? getComputedStyle(items[0]).listStyleType : "-";
  const links = document.querySelectorAll(".digest a[href]").length;
  const days = document.querySelectorAll('nav[aria-label="Issues"] button').length;
  return `bullets ${items.length} · marker ${marker} · links ${links} · days ${days}`;
}
```

Expect 5–8 bullets, `disc`, at least as many links as bullets and 5 days.
Check any requested change too. For ISSUE-2, capture both themes under
distinct filenames and reload in dark mode to check persistence.

## 3. Cleanup, even on failure

Close the MCP browser if opened. After any `up` attempt, capture
`scripts/servers.sh trace`, then run `scripts/servers.sh down` even if
startup, browser close or trace failed. Expect digest requests and `today`
and `fetch_issue` for newly written days. Finish with `git status --porcelain`.

## 4. Report

End with this report. Include only evidence from this run and list every
failure, unexpected result or blocked check under Findings.

```text
/verify report
Mode: offline (saved issues, 2026-12-08, stand-in model, memory store)
Static: Ruff <result> · format <result> · pytest <result> · lint <result> · typecheck <result>
Servers: page <PAGE_URL> · api <API_URL>
Page checks: <npm run check result>
Page: <dates opened and clicked, observed change>
Probe: <probe output>
Screenshots: <actual paths>
Trace:
  <scripts/servers.sh trace output>
Cleanup: <browser and server results>
Tree: clean | <git status lines>
Findings: none | <one line each>
```
