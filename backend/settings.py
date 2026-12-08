"""The one place that reads the environment."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")  # locally; on Vercel there is none


class MissingSetting(RuntimeError):
    """A required variable is unset; the message names it, never a value."""


def openrouter_api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise MissingSetting("OPENROUTER_API_KEY is not set")
    return key


def openrouter_model() -> str:
    return os.environ.get("OPENROUTER_MODEL") or "openai/gpt-6-luna"


def postgres_url() -> str | None:
    """The shared digest store; unset means digests live in memory only."""
    return os.environ.get("POSTGRES_URL") or None


def version() -> str:
    """The deployed commit, short; "dev" when not built by Vercel from git."""
    sha = os.environ.get("VERCEL_GIT_COMMIT_SHA", "")
    return sha[:7] if sha else "dev"


def vercel_env() -> str:
    """production, preview or development on Vercel; "local" anywhere else."""
    return os.environ.get("VERCEL_ENV") or "local"
