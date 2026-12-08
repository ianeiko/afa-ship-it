"""Read TLDR AI issues from tldr.tech, or from issues saved to disk.

Ported from the tldr-ai-digest skill's fetch_tldr.py. What it handles:

* Unpublished days. tldr.tech answers 200 for a missing date but redirects to
  the signup page, so an issue only counts if the final URL keeps the date,
  the page title says "TLDR AI <date>", and it holds at least one story.
* Weekends and gaps. The archive page lists the dates that exist.
* Ads. Sponsored items and TLDR's own promos are labelled, so they can be
  left out.
* Links. HTML-escaped and utm-tagged hrefs (even utm inside a #fragment) are
  cleaned, so the link in an issue is the one to cite.
"""

import datetime as dt
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://tldr.tech/ai"
UA = "Mozilla/5.0 (compatible; tldr-ai-digest/1.0)"
TOKEN = re.compile(r"(<article\b.*?</article>)|<h([1-6])\b[^>]*>(.*?)</h\2>", re.DOTALL)

# An issue: {date, url, subject, items}; an item: {section, title, label, link,
# blurb, kind}, where kind is "story", "sponsor" or "promo".
Issue = dict


def weekday(date: str) -> str:
    return dt.date.fromisoformat(date).strftime("%A")


def _text(fragment: str) -> str:
    t = re.sub(r"<[^>]+>", " ", fragment)
    t = html.unescape(html.unescape(t))
    return re.sub(r"\s+", " ", t).strip()


def _strip_utm(qs: str) -> str:
    if not qs:
        return qs
    keep = [
        (k, v)
        for k, v in urllib.parse.parse_qsl(qs, keep_blank_values=True)
        if not k.lower().startswith("utm_")
    ]
    return urllib.parse.urlencode(keep)


def clean_link(href: str) -> str:
    href = html.unescape(html.unescape(href)).strip()
    p = urllib.parse.urlsplit(href)
    frag = p.fragment
    if "?" in frag:  # e.g. "#summary?utm_source=tldrai"
        head, _, q = frag.partition("?")
        q = _strip_utm(q)
        frag = head + ("?" + q if q else "")
    query = _strip_utm(p.query)
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, query, frag))


def parse_archive(page: str) -> list[str]:
    """Issue dates the archive page links to, newest first."""
    found = re.findall(r'href="/ai/(\d{4}-\d{2}-\d{2})"', page)
    return sorted(set(found), reverse=True)


def parse_issue(date: str, final_url: str, page: str) -> tuple[Issue | None, str]:
    """Return (issue, "") or (None, why there is no issue)."""
    if date not in final_url or f"TLDR AI {date}" not in page:
        return None, "not published (the page redirects to the signup page)"
    subject, section, items = "", "", []
    headings_seen = 0
    for m in TOKEN.finditer(page):
        if m.group(1):
            items.append(_item(m.group(1), section))
            continue
        headings_seen += 1
        heading = _text(m.group(3))
        if headings_seen == 1:
            continue  # "TLDR AI <date>"
        if headings_seen == 2:
            subject = heading
            continue
        section = heading
    if not items:
        return None, "the page has no stories"
    issue = {"date": date, "url": f"{BASE}/{date}", "subject": subject, "items": items}
    return issue, ""


def _item(article: str, section: str) -> dict:
    h = re.search(r'href="([^"]+)"', article)
    t = re.search(r"<h3[^>]*>(.*?)</h3>", article, re.DOTALL)
    b = re.search(r'<div class="newsletter-html">(.*?)</div>', article, re.DOTALL)
    title = _text(t.group(1)) if t else ""
    link = clean_link(h.group(1)) if h else ""
    label = ""
    lm = re.search(r"\(([^()]*)\)\s*$", title)
    if lm:
        label, title = lm.group(1), title[: lm.start()].strip()
    host = urllib.parse.urlsplit(link).netloc.lower()
    if "sponsor" in label.lower():
        kind = "sponsor"
    elif host.endswith("tldr.tech"):
        kind = "promo"
    else:
        kind = "story"
    blurb = _text(b.group(1)) if b else ""
    return {
        "section": section,
        "title": title,
        "label": label,
        "link": link,
        "blurb": blurb,
        "kind": kind,
    }


def render(issue: Issue) -> str:
    """One issue as the text the model reads."""
    lines = [
        f"TLDR AI {issue['date']} ({weekday(issue['date'])}): {issue['subject']}",
        f"Issue page: {issue['url']}",
        "",
    ]
    for n, it in enumerate(issue["items"], 1):
        kind = {"sponsor": "SPONSOR, an ad", "promo": "TLDR PROMO, an ad"}
        tag = kind.get(it["kind"], "story")
        label = f" ({it['label']})" if it["label"] else ""
        lines += [
            f"[{n}] {tag} | {it['section']}",
            f"    Title: {it['title']}{label}",
            f"    Link: {it['link']}",
            f"    Blurb: {it['blurb']}",
            "",
        ]
    return "\n".join(lines)


class Live:
    """tldr.tech itself. Published issues are cached per date."""

    def __init__(self) -> None:
        self._issues: dict[str, Issue] = {}

    def _get(self, url: str) -> tuple[str, str | None]:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.geturl(), r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return url, "" if e.code == 404 else None
        except (urllib.error.URLError, TimeoutError):
            return url, None

    def dates(self) -> list[str]:
        _, page = self._get(BASE + "/archives")
        return parse_archive(page) if page else []

    def issue(self, date: str) -> tuple[Issue | None, str]:
        if date in self._issues:
            return self._issues[date], ""
        final, page = self._get(f"{BASE}/{date}")
        if page is None:
            return None, "tldr.tech could not be reached"
        issue, why = parse_issue(date, final, page)
        if issue:
            self._issues[date] = issue
        return issue, why


class Saved:
    """Issues saved as JSON, one file per date: no network, same on any day."""

    def __init__(self, folder: Path) -> None:
        files = sorted(folder.glob("*.json"))
        self._issues = {f.stem: json.loads(f.read_text()) for f in files}

    def dates(self) -> list[str]:
        return sorted(self._issues, reverse=True)

    def issue(self, date: str) -> tuple[Issue | None, str]:
        if date in self._issues:
            return self._issues[date], ""
        return None, "not published (the page redirects to the signup page)"
