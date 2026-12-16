"""The offline app that scripts/servers.sh serves: real tools, no key."""

from fastapi.testclient import TestClient

from tests.offline_app import app


def test_the_offline_app_writes_a_linked_list_from_the_fetched_issue(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    body = TestClient(app).get("/api/digest", params={"date": "2026-12-02"}).json()
    bullets = [line for line in body["digest"].splitlines() if line.startswith("- ")]
    assert 5 <= len(bullets) <= 8
    assert all("](https://" in line for line in bullets)
    assert body["issues"] == [
        {"date": "2026-12-02", "url": "https://tldr.tech/ai/2026-12-02"}
    ]
