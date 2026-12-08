"""The parser, on a saved page: no network."""

from pathlib import Path

import tldr

PAGE = (Path(__file__).parent / "pages" / "2026-12-07.html").read_text()


def test_a_published_issue_is_parsed():
    issue, why = tldr.parse_issue("2026-12-07", "https://tldr.tech/ai/2026-12-07", PAGE)
    assert why == ""
    assert issue["subject"].startswith("Gemini growth")
    ad, story = issue["items"]
    assert (ad["kind"], ad["label"]) == ("sponsor", "Sponsor")
    assert story["kind"] == "story"
    assert story["section"] == "Headlines & Launches"
    assert story["title"] == "OpenAI and Anthropic Joint Statement on Cryptography"


def test_tracking_parameters_are_dropped():
    issue, _ = tldr.parse_issue("2026-12-07", "https://tldr.tech/ai/2026-12-07", PAGE)
    assert all("utm_" not in item["link"] for item in issue["items"])
    link = "https://a.example/p?id=3&utm_source=tldr#top?utm_medium=x&k=1"
    assert tldr.clean_link(link) == "https://a.example/p?id=3#top?k=1"


def test_an_unpublished_day_redirects_to_signup():
    # tldr.tech answers 200 and lands on /ai, the signup page.
    issue, why = tldr.parse_issue(
        "2026-12-08", "https://tldr.tech/ai", "<h1>TLDR AI</h1>"
    )
    assert issue is None
    assert why.startswith("not published")


def test_saved_issues_list_newest_first():
    saved = tldr.Saved(Path(__file__).parent / "issues")
    assert saved.dates()[0] == "2026-12-07"
    issue, _ = saved.issue("2026-12-03")
    assert issue["date"] == "2026-12-03"
    assert saved.issue("2026-12-06")[0] is None  # a Sunday
