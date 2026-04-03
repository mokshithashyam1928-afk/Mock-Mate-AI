from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable

from app.core.config import settings


class Database:
    def __init__(self, db_path: str | Path | None = None) -> None:
        path = Path(db_path or settings.database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = path
        self._initialize()

    def connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize(self) -> None:
        with self.connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    job_description TEXT NOT NULL,
                    resume_text TEXT NOT NULL,
                    extracted_profile TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id)
                );

                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    question_text TEXT NOT NULL,
                    question_type TEXT NOT NULL,
                    position INTEGER NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(id)
                );

                CREATE TABLE IF NOT EXISTS answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question_id INTEGER NOT NULL,
                    answer_text TEXT NOT NULL,
                    submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (question_id) REFERENCES questions(id)
                );

                CREATE TABLE IF NOT EXISTS feedback_scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    answer_id INTEGER NOT NULL,
                    score INTEGER NOT NULL,
                    clarity_score INTEGER NOT NULL,
                    completeness_score INTEGER NOT NULL,
                    strengths TEXT NOT NULL,
                    gaps TEXT NOT NULL,
                    tips TEXT NOT NULL,
                    model_answer TEXT NOT NULL,
                    code_result TEXT,
                    FOREIGN KEY (answer_id) REFERENCES answers(id)
                );
                """
            )

    def execute(self, query: str, params: Iterable[Any] = ()) -> int:
        with self.connection() as conn:
            cursor = conn.execute(query, tuple(params))
            conn.commit()
            return int(cursor.lastrowid)

    def fetchone(self, query: str, params: Iterable[Any] = ()) -> sqlite3.Row | None:
        with self.connection() as conn:
            return conn.execute(query, tuple(params)).fetchone()

    def fetchall(self, query: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
        with self.connection() as conn:
            return list(conn.execute(query, tuple(params)).fetchall())


db = Database()
