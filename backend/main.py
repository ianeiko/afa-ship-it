from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import settings
from digest import Digest, build_digester


class DigestRequest(BaseModel):
    request: str = Field(min_length=1, max_length=200)


def create_app(digester: Digest | None = None) -> FastAPI:
    app = FastAPI(title="TLDR AI digest")
    given: dict[str, Digest | None] = {"digest": digester}

    @app.post("/api/digest")
    def post_digest(body: DigestRequest) -> dict:
        if given["digest"] is None:
            try:
                given["digest"] = build_digester()
            except settings.MissingSetting as error:
                raise HTTPException(503, f"/api/digest: {error}") from error
        result = given["digest"](body.request)
        return {"digest": result["digest"], "issues": result["issues"]}

    return app


app = create_app()
