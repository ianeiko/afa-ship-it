"""Code checks on a finished digest: no model, no network.

Each check takes the digest's Markdown and the text its tools returned, and
says what is wrong, or "" when it passes.
"""

import re

LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
URL = re.compile(r"https?://[^\s)\]]+")
BULLET = re.compile(r"\s*[-*+] ")


def _bullets(digest: str) -> list[str]:
    return [line for line in digest.splitlines() if BULLET.match(line)]


def markdown_links(digest: str, tools: str) -> str:
    """Every bullet, and the Worth a look line, links as [text](url): no bare URL."""
    worth = [ln for ln in digest.splitlines() if "Worth a look" in ln]
    lines = _bullets(digest) + worth
    bad = [ln for ln in lines if not LINK.search(ln) or URL.search(LINK.sub("", ln))]
    if not bad:
        return ""
    return f"{len(bad)} of {len(lines)} lines lack [text](url) or have a bare URL"


def bullet_count(digest: str, tools: str) -> str:
    n = len(_bullets(digest))
    return "" if 5 <= n <= 8 else f"{n} bullets, not 5 to 8"


def under_250_words(digest: str, tools: str) -> str:
    n = len(LINK.sub(r"\1", digest).split())
    return "" if n < 250 else f"{n} words"


def links_from_the_issue(digest: str, tools: str) -> str:
    urls = [u.rstrip(".,;:") for u in URL.findall(digest)]
    made_up = [u for u in urls if u not in tools]
    return f"not in the issue: {', '.join(made_up)}" if made_up else ""


CHECKS = [markdown_links, bullet_count, under_250_words, links_from_the_issue]
