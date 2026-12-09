import datetime as dt
import logging

from fastapi import FastAPI, HTTPException

import settings
import store
import tldr
from digest import Digest, build_digester

LATEST = 5  # how many recent issues the page offers
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")


def create_app(
    digester: Digest | None = None,
    source=None,
    shelf: store.Store | None = None,
) -> FastAPI:
    app = FastAPI(title="TLDR AI digest")
    source = source or tldr.Live()
    shelf = shelf or store.from_settings()
    given: dict[str, Digest | None] = {"digest": digester}

    @app.get("/api/health")
    def get_health() -> dict:
        return {"ok": True, "version": settings.version()}

    @app.get("/api/issues")
    def get_issues() -> dict:
        return {"dates": source.dates()[:LATEST]}

    @app.get("/api/digest")
    def get_digest(date: dt.date | None = None) -> dict:
        published = source.dates()
        if not published:
            raise HTTPException(502, "tldr.tech could not be reached.")
        day = date.isoformat() if date else published[0]
        if day not in published:
            raise HTTPException(
                404, f"No TLDR AI issue for {day} ({tldr.weekday(day)})."
            )
        entry = shelf.get(day)
        if entry is None:
            entry = _write(day)
        return {"date": day, **entry}

    def _write(day: str) -> dict:
        if given["digest"] is None:
            try:
                given["digest"] = build_digester(source=source)
            except settings.MissingSetting as error:
                raise HTTPException(503, f"/api/digest: {error}") from error
        result = given["digest"](f"The TLDR AI issue of {day}")
        entry = {"digest": result["digest"], "issues": result["issues"]}
        if any(issue["date"] == day for issue in entry["issues"]):
            shelf.put(day, entry)  # only a digest that read its issue is kept
        return entry

    return app


app = create_app()
