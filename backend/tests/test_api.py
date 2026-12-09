"""The API: the page asks for a day's digest; the model runs once per issue."""

import datetime as dt
from pathlib import Path

from fastapi.testclient import TestClient

import store
import tldr
from main import create_app

SAVED = tldr.Saved(Path(__file__).parent / "issues")


class Counting:
    """A digester that writes one fixed digest per request and counts calls."""

    def __init__(self, fetches: bool = True) -> None:
        self.requests: list[str] = []
        self.fetches = fetches

    def __call__(self, request: str) -> dict:
        self.requests.append(request)
        date = request.split()[-1]
        issues = [{"date": date, "url": f"{tldr.BASE}/{date}"}] if self.fetches else []
        return {"digest": f"**Digest of {date}**", "issues": issues, "messages": []}


def app_with(digester=None, shelf=None) -> TestClient:
    return TestClient(create_app(digester, source=SAVED, shelf=shelf or store.Memory()))


def test_issues_lists_the_five_latest_published_dates():
    body = app_with(Counting()).get("/api/issues").json()
    assert body == {
        "dates": ["2026-12-07", "2026-12-04", "2026-12-03", "2026-12-02", "2026-12-01"]
    }


def test_no_date_means_the_latest_issue():
    digester = Counting()
    body = app_with(digester).get("/api/digest").json()
    assert body == {
        "date": "2026-12-07",
        "digest": "**Digest of 2026-12-07**",
        "issues": [{"date": "2026-12-07", "url": "https://tldr.tech/ai/2026-12-07"}],
    }
    assert digester.requests == ["The TLDR AI issue of 2026-12-07"]


def test_the_model_runs_once_per_issue():
    digester = Counting()
    client = app_with(digester)
    first = client.get("/api/digest", params={"date": "2026-12-03"}).json()
    again = client.get("/api/digest", params={"date": "2026-12-03"}).json()
    assert first == again
    assert digester.requests == ["The TLDR AI issue of 2026-12-03"]


def test_a_stored_digest_is_served_without_a_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    shelf = store.Memory()
    shelf.put("2026-12-07", {"digest": "**Stored**", "issues": []})
    body = app_with(shelf=shelf).get("/api/digest").json()
    assert body["digest"] == "**Stored**"


def test_no_key_is_a_503_that_names_the_variable(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    response = app_with().get("/api/digest")
    assert response.status_code == 503
    assert "OPENROUTER_API_KEY" in response.json()["detail"]


def test_a_day_with_no_issue_is_a_404_and_never_reaches_the_model():
    digester = Counting()
    response = app_with(digester).get("/api/digest", params={"date": "2026-12-05"})
    assert response.status_code == 404
    assert response.json()["detail"] == "No TLDR AI issue for 2026-12-05 (Saturday)."
    assert digester.requests == []


def test_not_a_date_is_refused():
    assert (
        app_with(Counting()).get("/api/digest", params={"date": "Monday"}).status_code
        == 422
    )


def test_a_digest_that_skipped_its_issue_is_not_stored():
    digester = Counting(fetches=False)
    client = app_with(digester)
    client.get("/api/digest")
    client.get("/api/digest")
    assert len(digester.requests) == 2


def test_memory_store_round_trip():
    shelf = store.Memory()
    assert shelf.get("2026-12-07") is None
    shelf.put("2026-12-07", {"digest": "d", "issues": []})
    assert shelf.get("2026-12-07") == {"digest": "d", "issues": []}


def test_no_database_url_means_memory(monkeypatch):
    monkeypatch.delenv("POSTGRES_URL", raising=False)
    assert isinstance(store.from_settings(), store.Memory)


def test_the_dates_are_real_dates():
    for date in app_with(Counting()).get("/api/issues").json()["dates"]:
        dt.date.fromisoformat(date)


def test_each_environment_has_its_own_table(monkeypatch):
    monkeypatch.setenv("VERCEL_ENV", "production")
    assert store.table_name() == "digests"
    monkeypatch.setenv("VERCEL_ENV", "preview")
    assert store.table_name() == "digests_preview"
    monkeypatch.delenv("VERCEL_ENV")
    assert store.table_name() == "digests_local"


def test_health_needs_no_key_and_names_the_commit(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("VERCEL_GIT_COMMIT_SHA", raising=False)
    assert app_with().get("/api/health").json() == {"ok": True, "version": "dev"}
    monkeypatch.setenv("VERCEL_GIT_COMMIT_SHA", "0123456789abcdef")
    assert app_with().get("/api/health").json() == {"ok": True, "version": "0123456"}
