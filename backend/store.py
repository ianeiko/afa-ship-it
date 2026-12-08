"""Where finished digests are kept, one per issue date, shared by every visitor.

`Postgres` when POSTGRES_URL is set (on Vercel, the Supabase store fills it
in); otherwise `Memory`, which forgets on restart: enough for tests and for a
laptop with no database. Each environment has its own table (`digests` in
production, `digests_preview`, `digests_local`), so a preview never writes
a digest that production serves.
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


def table_name() -> str:
    """One table per environment, so a preview never writes what production serves."""
    env = settings.vercel_env()
    return "digests" if env == "production" else f"digests_{env}"


SCHEMA = """
create table if not exists {table} (
    date date primary key,
    digest text not null,
    issues jsonb not null,
    created_at timestamptz not null default now()
);
alter table {table} enable row level security;
"""


class Postgres:
    """One connection per call: a serverless function holds no pool."""

    def __init__(self, url: str, table: str) -> None:
        self._url = driver_url(url)
        self._table = table  # from table_name(): a fixed name, never user input
        self._ready = False

    def _connect(self):
        conn = psycopg.connect(self._url, prepare_threshold=None, connect_timeout=10)
        if not self._ready:
            with conn.transaction():
                conn.execute(SCHEMA.format(table=self._table))
            self._ready = True
        return conn

    def get(self, date: str) -> Entry | None:
        with self._connect() as conn:
            row = conn.execute(
                f"select digest, issues from {self._table} where date = %s", (date,)
            ).fetchone()
        return {"digest": row[0], "issues": row[1]} if row else None

    def put(self, date: str, entry: Entry) -> None:
        with self._connect() as conn:
            conn.execute(
                f"insert into {self._table} (date, digest, issues) values (%s, %s, %s)"
                " on conflict (date) do nothing",
                (date, entry["digest"], json.dumps(entry["issues"])),
            )


def from_settings() -> Store:
    url = settings.postgres_url()
    return Postgres(url, table_name()) if url else Memory()
