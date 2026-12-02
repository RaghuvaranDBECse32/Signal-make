"""Dataset persistence: SQLite for local development, PostgreSQL for hosted deployments.

Only public review text, date, rating and derived analysis are stored; no reviewer
names, emails or device identifiers are collected.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from .models import ALL_COLUMNS

_SCHEMA = """
CREATE TABLE IF NOT EXISTS datasets (
    id TEXT PRIMARY KEY, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
    app_json TEXT NOT NULL, label TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    dataset_id TEXT NOT NULL, review_id TEXT NOT NULL, text TEXT NOT NULL, date TEXT NOT NULL,
    rating REAL, source TEXT NOT NULL, origin TEXT NOT NULL, score REAL NOT NULL,
    sentiment TEXT NOT NULL, strength REAL NOT NULL, topics TEXT NOT NULL,
    PRIMARY KEY (dataset_id, review_id)
);
"""


class DatasetNotFound(LookupError):
    pass


def _now() -> str:
    return datetime.now(UTC).replace(tzinfo=None).isoformat(timespec="seconds")


class Repository:
    """Thin SQL repository. ``?`` placeholders are rewritten to ``%s`` for PostgreSQL."""

    def __init__(self, database_url: str):
        self.url = database_url
        self.postgres = database_url.startswith(("postgres://", "postgresql://"))
        self._lock = threading.Lock()
        self._memory_conn: sqlite3.Connection | None = None
        if not self.postgres:
            self._sqlite_path = database_url.removeprefix("sqlite:///")
            if self._sqlite_path != ":memory:":
                Path(self._sqlite_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    # -- connection plumbing -------------------------------------------------
    def _connect(self) -> Any:
        if self.postgres:  # pragma: no cover - requires a PostgreSQL server
            import psycopg

            return psycopg.connect(self.url)
        if self._sqlite_path == ":memory:":
            if self._memory_conn is None:
                self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
            return self._memory_conn
        conn = sqlite3.connect(self._sqlite_path, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.postgres else sql

    def _run(self, sql: str, params: tuple[Any, ...] = (), many: list[tuple[Any, ...]] | None = None) -> list[tuple[Any, ...]]:
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.cursor()
                if many is not None:
                    cur.executemany(self._sql(sql), many)
                else:
                    cur.execute(self._sql(sql), params)
                rows = cur.fetchall() if cur.description else []
                conn.commit()
                return list(rows)
            finally:
                if conn is not self._memory_conn:
                    conn.close()

    def _init_schema(self) -> None:
        for statement in [s.strip() for s in _SCHEMA.split(";") if s.strip()]:
            self._run(statement)


    def close(self) -> None:
        """Release the shared in-memory SQLite connection during app shutdown."""
        with self._lock:
            if self._memory_conn is not None:
                self._memory_conn.close()
                self._memory_conn = None

    # -- API -----------------------------------------------------------------
    def create_dataset(self, app: dict[str, Any], label: str) -> str:
        dataset_id = uuid.uuid4().hex
        now = _now()
        self._run(
            "INSERT INTO datasets (id, created_at, updated_at, app_json, label) VALUES (?, ?, ?, ?, ?)",
            (dataset_id, now, now, json.dumps(app), label),
        )
        return dataset_id

    def get_dataset(self, dataset_id: str) -> dict[str, Any]:
        rows = self._run("SELECT id, created_at, updated_at, app_json, label FROM datasets WHERE id = ?", (dataset_id,))
        if not rows:
            raise DatasetNotFound(dataset_id)
        did, created, updated, app_json, label = rows[0]
        count = self._run("SELECT COUNT(*) FROM reviews WHERE dataset_id = ?", (dataset_id,))[0][0]
        return {
            "id": did, "created_at": created, "updated_at": updated,
            "app": json.loads(app_json), "label": label, "review_count": int(count),
        }

    def update_app(self, dataset_id: str, app: dict[str, Any]) -> None:
        self._run("UPDATE datasets SET app_json = ?, updated_at = ? WHERE id = ?", (json.dumps(app), _now(), dataset_id))

    def add_reviews(self, dataset_id: str, df: pd.DataFrame) -> int:
        """Insert analysed rows, ignoring duplicates. Returns the number of new rows."""
        self.get_dataset(dataset_id)
        before = self.get_dataset(dataset_id)["review_count"]
        if not df.empty:
            records = [
                (
                    dataset_id, r.review_id, r.text, pd.Timestamp(r.date).isoformat(),
                    None if pd.isna(r.rating) else float(r.rating), r.source, r.origin,
                    float(r.score), r.sentiment, float(r.strength), r.topics,
                )
                for r in df.itertuples()
            ]
            self._run(
                "INSERT INTO reviews (dataset_id, review_id, text, date, rating, source, origin, score, sentiment, strength, topics) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (dataset_id, review_id) DO NOTHING",
                many=records,
            )
        self._run("UPDATE datasets SET updated_at = ? WHERE id = ?", (_now(), dataset_id))
        return self.get_dataset(dataset_id)["review_count"] - before

    def get_reviews(self, dataset_id: str) -> pd.DataFrame:
        self.get_dataset(dataset_id)
        rows = self._run(
            "SELECT review_id, text, date, rating, source, origin, score, sentiment, strength, topics "
            "FROM reviews WHERE dataset_id = ?",
            (dataset_id,),
        )
        frame = pd.DataFrame(rows, columns=ALL_COLUMNS)
        frame["date"] = pd.to_datetime(frame["date"])
        frame["rating"] = pd.to_numeric(frame["rating"])
        return frame

    def delete_expired(self, ttl_days: int) -> int:
        cutoff = (datetime.now(UTC).replace(tzinfo=None) - timedelta(days=ttl_days)).isoformat(timespec="seconds")
        old = [r[0] for r in self._run("SELECT id FROM datasets WHERE updated_at < ?", (cutoff,))]
        for dataset_id in old:
            self._run("DELETE FROM reviews WHERE dataset_id = ?", (dataset_id,))
            self._run("DELETE FROM datasets WHERE id = ?", (dataset_id,))
        return len(old)

    def ping(self) -> bool:
        try:
            self._run("SELECT 1")
            return True
        except Exception:
            return False
