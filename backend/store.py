"""Where finished digests are kept, one per issue date, shared by every visitor.

`Postgres` when POSTGRES_URL is set (on Vercel, the Supabase store fills it
in); otherwise `Memory`, which forgets on restart: enough for tests and for a
laptop with no database.
"""

import json
import urllib.parse
from typing import Protocol

import psycopg

import settings

Entry = dict  # {"digest": str, "issues": [{"date", "url"}]}


class Store(Protocol):
    def get(self, date: str) -> Entry | None: ...
    def put(self, date: str, entry: Entry) -> None: ...


class Memory:
    def __init__(self) -> None:
        self._entries: dict[str, Entry] = {}

    def get(self, date: str) -> Entry | None:
        return self._entries.get(date)

    def put(self, date: str, entry: Entry) -> None:
        self._entries.setdefault(date, entry)


def driver_url(url: str) -> str:
    """Drop query parameters libpq rejects (Supabase adds `supa=...`)."""
    parts = urllib.parse.urlsplit(url)
    keep = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query) if k == "sslmode"]
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(keep)))


SCHEMA = """
create table if not exists digests (
    date date primary key,
    digest text not null,
    issues jsonb not null,
    created_at timestamptz not null default now()
);
alter table digests enable row level security;
"""


class Postgres:
    """One connection per call: a serverless function holds no pool."""

    def __init__(self, url: str) -> None:
        self._url = driver_url(url)
        self._ready = False

    def _connect(self):
        conn = psycopg.connect(self._url, prepare_threshold=None, connect_timeout=10)
        if not self._ready:
            with conn.transaction():
                conn.execute(SCHEMA)
            self._ready = True
        return conn

    def get(self, date: str) -> Entry | None:
        with self._connect() as conn:
            row = conn.execute(
                "select digest, issues from digests where date = %s", (date,)
            ).fetchone()
        return {"digest": row[0], "issues": row[1]} if row else None

    def put(self, date: str, entry: Entry) -> None:
        with self._connect() as conn:
            conn.execute(
                "insert into digests (date, digest, issues) values (%s, %s, %s)"
                " on conflict (date) do nothing",
                (date, entry["digest"], json.dumps(entry["issues"])),
            )


def from_settings() -> Store:
    url = settings.postgres_url()
    return Postgres(url) if url else Memory()
