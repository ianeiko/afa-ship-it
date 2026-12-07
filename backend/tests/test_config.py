from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_config_returns_picked_rules():
    card = client.get("/api/cards").json()["cards"][0]
    option = next(o for o in card["options"] if o["extendSelect"] or o["ignore"])
    response = client.post("/api/config", json={"picks": {card["id"]: option["id"]}})
    assert response.status_code == 200
    config = response.json()["config"]
    assert "[lint]" in config
    for code in option["extendSelect"] + option["ignore"]:
        assert f'"{code}"' in config


def test_config_rejects_unknown_option():
    response = client.post("/api/config", json={"picks": {"nope": "a"}})
    assert response.status_code == 404


def test_health_gives_short_commit(monkeypatch):
    monkeypatch.setenv("VERCEL_GIT_COMMIT_SHA", "abcdef0123")
    assert client.get("/api/health").json() == {"ok": True, "version": "abcdef0"}
