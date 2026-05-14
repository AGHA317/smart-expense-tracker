"""
DatabaseManager
===============

A singleton class that manages SQLite connections and schema creation.

OOP concepts demonstrated:
- **Encapsulation**: the connection logic and SQL schema are hidden
  behind clean public methods.
- **Abstraction**: callers don't deal with raw sqlite3 details; they
  use `query()`, `execute()`, `fetch_one()`.
- **Singleton pattern**: ensures a single coordinator for the DB path.
"""
import sqlite3
import os
from pathlib import Path
from typing import Any, Iterable, Optional


class DatabaseManager:
    """Coordinates all access to the SQLite database."""

    _instance: Optional["DatabaseManager"] = None

    def __new__(cls, *args, **kwargs):
        # Singleton: only one DatabaseManager per process.
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, db_path: Optional[str] = None):
        # Guard against re-initialising the singleton.
        if getattr(self, "_initialised", False):
            return
        self._db_path = db_path or "instance/expense_tracker.db"
        # Ensure parent directory exists.
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialised = True

    # ---- Public encapsulated property --------------------------------
    @property
    def db_path(self) -> str:
        return self._db_path

    def set_db_path(self, path: str) -> None:
        """Allow the app factory to override the DB path at startup."""
        self._db_path = path
        Path(self._db_path).parent.mkdir(parents=True, exist_ok=True)

    # ---- Connection helpers ------------------------------------------
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row  # dict-like row access
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def query(self, sql: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
        """Run a SELECT and return all rows."""
        with self._connect() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchall()

    def fetch_one(self, sql: str, params: Iterable[Any] = ()) -> Optional[sqlite3.Row]:
        """Run a SELECT and return a single row (or None)."""
        with self._connect() as conn:
            cur = conn.execute(sql, params)
            return cur.fetchone()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> int:
        """Run an INSERT/UPDATE/DELETE and return lastrowid."""
        with self._connect() as conn:
            cur = conn.execute(sql, params)
            conn.commit()
            return cur.lastrowid

    def execute_many(self, sql: str, seq_of_params: Iterable[Iterable[Any]]) -> None:
        with self._connect() as conn:
            conn.executemany(sql, seq_of_params)
            conn.commit()

    # ---- Schema -------------------------------------------------------
    def init_schema(self) -> None:
        """Create all tables if they don't exist."""
        schema = """
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    UNIQUE NOT NULL,
            email         TEXT    UNIQUE NOT NULL,
            password_hash TEXT    NOT NULL,
            created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS categories (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name    TEXT    NOT NULL,
            icon    TEXT    DEFAULT '🏷️',
            type    TEXT    NOT NULL CHECK(type IN ('income','expense')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE (user_id, name, type)
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            category_id INTEGER,
            type        TEXT    NOT NULL CHECK(type IN ('income','expense')),
            amount      REAL    NOT NULL CHECK(amount >= 0),
            description TEXT    DEFAULT '',
            date        TEXT    NOT NULL,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (user_id)     REFERENCES users(id)      ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS budgets (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            category_id INTEGER,
            amount      REAL    NOT NULL CHECK(amount >= 0),
            month       INTEGER NOT NULL CHECK(month BETWEEN 1 AND 12),
            year        INTEGER NOT NULL,
            FOREIGN KEY (user_id)     REFERENCES users(id)      ON DELETE CASCADE,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
            UNIQUE (user_id, category_id, month, year)
        );

        CREATE INDEX IF NOT EXISTS idx_txn_user_date  ON transactions(user_id, date);
        CREATE INDEX IF NOT EXISTS idx_txn_category   ON transactions(category_id);
        CREATE INDEX IF NOT EXISTS idx_budget_user    ON budgets(user_id, year, month);
        """
        with self._connect() as conn:
            conn.executescript(schema)
            conn.commit()
