"""Database helpers for plagiarism report storage."""

import sqlite3


class Database:
    def __init__(self, path: str = "plagiarism.db"):
        self.path = path

    def connect(self):
        return sqlite3.connect(self.path)

    def initialize(self):
        with self.connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY, similarity REAL, details TEXT)"
            )
            conn.commit()
