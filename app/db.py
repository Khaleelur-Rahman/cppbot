"""
SQLite database layer with simple schema versioning.

Schema version history:
  v1 – initial schema (users, sent_lessons)
"""

from __future__ import annotations

import sqlite3
import logging
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 1

_DDL_SCHEMA_VERSION = """
CREATE TABLE IF NOT EXISTS schema_version (
    version     INTEGER PRIMARY KEY,
    applied_at  TEXT NOT NULL
);
"""

_DDL_USERS = """
CREATE TABLE IF NOT EXISTS users (
    chat_id         INTEGER PRIMARY KEY,
    username        TEXT,
    first_name      TEXT,
    level           TEXT    NOT NULL DEFAULT 'advanced',
    focus_tags      TEXT    NOT NULL DEFAULT '',      -- comma-separated
    send_hour       INTEGER NOT NULL DEFAULT 8,
    send_minute     INTEGER NOT NULL DEFAULT 0,
    timezone        TEXT    NOT NULL DEFAULT 'Asia/Singapore',
    current_day     INTEGER NOT NULL DEFAULT 1,       -- 1-based lesson day index
    streak          INTEGER NOT NULL DEFAULT 0,
    paused          INTEGER NOT NULL DEFAULT 0,       -- 0 = active, 1 = paused
    last_sent_date  TEXT,                             -- ISO date string 'YYYY-MM-DD'
    joined_at       TEXT    NOT NULL
);
"""

_DDL_SENT_LESSONS = """
CREATE TABLE IF NOT EXISTS sent_lessons (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id     INTEGER NOT NULL,
    day_index   INTEGER NOT NULL,
    sent_date   TEXT    NOT NULL,   -- ISO date 'YYYY-MM-DD'
    sent_at     TEXT    NOT NULL,   -- ISO datetime
    UNIQUE(chat_id, sent_date)      -- idempotency: one lesson per user per day
);
"""

_DDL_INDICES = [
    "CREATE INDEX IF NOT EXISTS idx_sent_chat ON sent_lessons(chat_id);",
]


def _migrate(conn: sqlite3.Connection) -> None:
    """Apply any pending migrations."""
    conn.execute(_DDL_SCHEMA_VERSION)
    conn.execute(_DDL_USERS)
    conn.execute(_DDL_SENT_LESSONS)
    for idx_sql in _DDL_INDICES:
        conn.execute(idx_sql)

    row = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
    current = row[0] if row and row[0] is not None else 0

    if current < 1:
        conn.execute(
            "INSERT OR IGNORE INTO schema_version (version, applied_at) VALUES (?, ?)",
            (1, datetime.utcnow().isoformat()),
        )
        logger.info("Applied schema migration v1")

    conn.commit()


class Database:
    """Thread-safe SQLite wrapper using check_same_thread=False."""

    def __init__(self, db_path: str) -> None:
        path = Path(db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self._path = str(path)
        self._conn = sqlite3.connect(
            self._path,
            check_same_thread=False,
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        _migrate(self._conn)

    @contextmanager
    def _cursor(self):
        cur = self._conn.cursor()
        try:
            yield cur
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise
        finally:
            cur.close()

    # ------------------------------------------------------------------
    # User operations
    # ------------------------------------------------------------------

    def upsert_user(
        self,
        chat_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
    ) -> None:
        """Insert user if not exists; update name fields if changed."""
        with self._cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (chat_id, username, first_name, joined_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(chat_id) DO UPDATE SET
                    username   = excluded.username,
                    first_name = excluded.first_name
                """,
                (chat_id, username, first_name, datetime.utcnow().isoformat()),
            )

    def get_user(self, chat_id: int) -> Optional[sqlite3.Row]:
        cur = self._conn.cursor()
        row = cur.execute(
            "SELECT * FROM users WHERE chat_id = ?", (chat_id,)
        ).fetchone()
        cur.close()
        return row

    def set_level(self, chat_id: int, level: str) -> None:
        with self._cursor() as cur:
            cur.execute(
                "UPDATE users SET level = ? WHERE chat_id = ?", (level, chat_id)
            )

    def set_focus(self, chat_id: int, tags: list[str]) -> None:
        with self._cursor() as cur:
            cur.execute(
                "UPDATE users SET focus_tags = ? WHERE chat_id = ?",
                (",".join(tags), chat_id),
            )

    def set_send_time(self, chat_id: int, hour: int, minute: int) -> None:
        with self._cursor() as cur:
            cur.execute(
                "UPDATE users SET send_hour = ?, send_minute = ? WHERE chat_id = ?",
                (hour, minute, chat_id),
            )

    def set_timezone(self, chat_id: int, tz: str) -> None:
        with self._cursor() as cur:
            cur.execute(
                "UPDATE users SET timezone = ? WHERE chat_id = ?", (tz, chat_id)
            )

    def set_paused(self, chat_id: int, paused: bool) -> None:
        with self._cursor() as cur:
            cur.execute(
                "UPDATE users SET paused = ? WHERE chat_id = ?",
                (1 if paused else 0, chat_id),
            )

    def advance_day(self, chat_id: int, today: date) -> None:
        """Increment current_day, update streak and last_sent_date."""
        user = self.get_user(chat_id)
        if not user:
            return
        last = user["last_sent_date"]
        yesterday = (
            date.fromisoformat(last) if last else None
        )
        # Streak logic
        if yesterday is not None:
            delta = (today - yesterday).days
            if delta == 1:
                new_streak = user["streak"] + 1
            elif delta == 0:
                new_streak = user["streak"]  # same day, no change
            else:
                new_streak = 1  # broke streak
        else:
            new_streak = 1

        new_day = user["current_day"] + 1

        with self._cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET current_day = ?, streak = ?, last_sent_date = ?
                WHERE chat_id = ?
                """,
                (new_day, new_streak, today.isoformat(), chat_id),
            )

    def reset_progress(self, chat_id: int) -> None:
        with self._cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET current_day = 1, streak = 0, last_sent_date = NULL
                WHERE chat_id = ?
                """,
                (chat_id,),
            )
            cur.execute(
                "DELETE FROM sent_lessons WHERE chat_id = ?", (chat_id,)
            )

    # ------------------------------------------------------------------
    # Sent-lesson tracking (idempotency)
    # ------------------------------------------------------------------

    def already_sent_today(self, chat_id: int, today: date) -> bool:
        """Return True if a lesson was already recorded as sent today."""
        cur = self._conn.cursor()
        row = cur.execute(
            "SELECT 1 FROM sent_lessons WHERE chat_id = ? AND sent_date = ?",
            (chat_id, today.isoformat()),
        ).fetchone()
        cur.close()
        return row is not None

    def record_sent(self, chat_id: int, day_index: int, today: date) -> None:
        """Record that a lesson was sent. Silently ignores duplicate."""
        with self._cursor() as cur:
            cur.execute(
                """
                INSERT OR IGNORE INTO sent_lessons (chat_id, day_index, sent_date, sent_at)
                VALUES (?, ?, ?, ?)
                """,
                (chat_id, day_index, today.isoformat(), datetime.utcnow().isoformat()),
            )

    # ------------------------------------------------------------------
    # Query helpers
    # ------------------------------------------------------------------

    def get_all_active_users(self) -> list[sqlite3.Row]:
        """Return all non-paused users."""
        cur = self._conn.cursor()
        rows = cur.execute(
            "SELECT * FROM users WHERE paused = 0"
        ).fetchall()
        cur.close()
        return rows

    def get_completion_log(self, chat_id: int) -> list[sqlite3.Row]:
        cur = self._conn.cursor()
        rows = cur.execute(
            "SELECT * FROM sent_lessons WHERE chat_id = ? ORDER BY sent_date",
            (chat_id,),
        ).fetchall()
        cur.close()
        return rows

    def close(self) -> None:
        self._conn.close()
