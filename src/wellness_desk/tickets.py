"""Hand-off tickets for a human to pick up, stored in SQLite."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    reason TEXT NOT NULL,
    message TEXT NOT NULL,
    transcript TEXT NOT NULL
)
"""


class TicketStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db_path)) as conn, conn:
            conn.execute(_SCHEMA)

    def open(self, reason: str, message: str, transcript: list[dict[str, str]]) -> int:
        """Save a ticket with the conversation so far; returns the ticket number."""
        turns = [{"role": t["role"], "content": t["content"]} for t in transcript]
        with closing(sqlite3.connect(self.db_path)) as conn, conn:
            cur = conn.execute(
                "INSERT INTO tickets (created_at, reason, message, transcript) VALUES (?, ?, ?, ?)",
                (datetime.now().isoformat(timespec="seconds"), reason, message, json.dumps(turns)),
            )
            return int(cur.lastrowid)

    def all(self) -> list[dict]:
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM tickets ORDER BY id").fetchall()
        return [dict(r) | {"transcript": json.loads(r["transcript"])} for r in rows]
