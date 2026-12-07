"""Optional SQLite metadata store; never stores submitted source text."""

import json
import sqlite3
from datetime import datetime, timezone
from contextlib import contextmanager


class Database:
    def __init__(self, path: str = "plagiarism.db"):
        self.path = path

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        return connection

    @contextmanager
    def _connection(self):
        connection = self.connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        with self._connection() as conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY,
                similarity REAL NOT NULL,
                details TEXT NOT NULL
            )""")
            existing = {row["name"] for row in conn.execute("PRAGMA table_info(reports)")}
            # Add metadata columns in place so prior project databases remain readable.
            for name, definition in (("created_at", "TEXT NOT NULL DEFAULT ''"),
                                     ("file1", "TEXT NOT NULL DEFAULT ''"),
                                     ("file2", "TEXT NOT NULL DEFAULT ''"),
                                     ("language", "TEXT NOT NULL DEFAULT ''")):
                if name not in existing:
                    conn.execute(f"ALTER TABLE reports ADD COLUMN {name} {definition}")

    def save_report(self, result: dict) -> int:
        """Persist analysis metadata only; matched source fragments are omitted."""
        details = json.dumps({"methods": result.get("methods", []),
                              "summary": result.get("summary", "")})
        with self._connection() as conn:
            cursor = conn.execute(
                "INSERT INTO reports(created_at,file1,file2,language,similarity,details) VALUES(?,?,?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(), result["file1"], result["file2"],
                 result["language"], float(result["similarity"]), details),
            )
            return cursor.lastrowid

    def list_reports(self, limit: int = 50):
        """Return recent report metadata; limit is clamped before SQL use."""
        limit = min(max(int(limit), 1), 500)
        with self._connection() as conn:
            return [dict(row) for row in conn.execute(
                "SELECT id,created_at,file1,file2,language,similarity,details FROM reports ORDER BY id DESC LIMIT ?",
                (limit,),
            )]
