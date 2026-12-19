"""Dual-driver database layer supporting MySQL (PyMySQL) and SQLite fallback.

Uses parameterized queries exclusively. Avoids compiled Cython ORM extensions
so the backend runs reliably in Application Control-restricted environments.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator
from urllib.parse import urlparse

import pymysql
from pymysql.cursors import DictCursor
from werkzeug.security import generate_password_hash


@dataclass
class DBConfig:
    dialect: str  # "mysql" or "sqlite"
    sqlite_path: str | None = None
    host: str = "127.0.0.1"
    port: int = 3306
    user: str = "root"
    password: str = ""
    database: str = "trustpay"


def parse_database_url(url: str) -> DBConfig:
    if url.startswith("sqlite:///"):
        raw_path = url[len("sqlite:///") :]
        return DBConfig(dialect="sqlite", sqlite_path=raw_path)
    if url.startswith("mysql"):
        parsed = urlparse(url)
        return DBConfig(
            dialect="mysql",
            host=parsed.hostname or "127.0.0.1",
            port=parsed.port or 3306,
            user=parsed.username or "root",
            password=parsed.password or "",
            database=(parsed.path or "/trustpay").lstrip("/") or "trustpay",
        )
    raise ValueError(f"Unsupported DATABASE_URL scheme: {url}")


class DatabaseManager:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.cfg = parse_database_url(database_url)

    def _adapt_sql(self, sql: str) -> str:
        if self.cfg.dialect == "mysql":
            return sql.replace("?", "%s")
        return sql

    @contextmanager
    def connection(self) -> Iterator[Any]:
        if self.cfg.dialect == "sqlite":
            assert self.cfg.sqlite_path is not None
            if self.cfg.sqlite_path != ":memory:":
                Path(self.cfg.sqlite_path).parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(self.cfg.sqlite_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        else:
            conn = pymysql.connect(
                host=self.cfg.host,
                port=self.cfg.port,
                user=self.cfg.user,
                password=self.cfg.password,
                database=self.cfg.database,
                cursorclass=DictCursor,
                autocommit=False,
            )
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> int:
        adapted = self._adapt_sql(sql)
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(adapted, params)
            return int(cur.lastrowid or 0)

    def fetch_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        adapted = self._adapt_sql(sql)
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(adapted, params)
            row = cur.fetchone()
            return dict(row) if row is not None else None

    def fetch_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        adapted = self._adapt_sql(sql)
        with self.connection() as conn:
            cur = conn.cursor()
            cur.execute(adapted, params)
            rows = cur.fetchall()
            return [dict(r) for r in rows]

    def init_schema(self) -> None:
        if self.cfg.dialect == "sqlite":
            ddl_statements = [
                """
                CREATE TABLE IF NOT EXISTS admin_users (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT NOT NULL UNIQUE,
                  email TEXT NOT NULL UNIQUE,
                  password_hash TEXT NOT NULL,
                  role TEXT NOT NULL DEFAULT 'analyst',
                  is_active INTEGER NOT NULL DEFAULT 1,
                  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                  last_login_at TEXT NULL
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS revoked_tokens (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  jti TEXT NOT NULL UNIQUE,
                  revoked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS transactions (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  transaction_ref TEXT NOT NULL UNIQUE,
                  time_seconds REAL NOT NULL,
                  amount REAL NOT NULL,
                  currency TEXT NOT NULL DEFAULT 'USD',
                  channel TEXT NOT NULL DEFAULT 'CARD_ONLINE',
                  merchant_name TEXT NOT NULL DEFAULT 'General Merchant',
                  features_json TEXT NOT NULL,
                  created_by_user_id INTEGER NULL,
                  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (created_by_user_id) REFERENCES admin_users(id) ON DELETE SET NULL
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS prediction_history (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  transaction_id INTEGER NOT NULL,
                  model_name TEXT NOT NULL,
                  fraud_probability REAL NOT NULL,
                  fraud_probability_percent REAL NOT NULL,
                  predicted_class INTEGER NOT NULL,
                  predicted_label TEXT NOT NULL,
                  decision_threshold REAL NOT NULL,
                  risk_level TEXT NOT NULL,
                  suggested_action TEXT NOT NULL,
                  auto_decline_enabled INTEGER NOT NULL DEFAULT 0,
                  limitations_json TEXT NOT NULL,
                  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS fraud_alerts (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  transaction_id INTEGER NOT NULL,
                  prediction_id INTEGER NOT NULL,
                  risk_level TEXT NOT NULL,
                  status TEXT NOT NULL DEFAULT 'OPEN',
                  assigned_to_user_id INTEGER NULL,
                  reviewed_by_user_id INTEGER NULL,
                  review_notes TEXT NULL,
                  reviewed_at TEXT NULL,
                  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (transaction_id) REFERENCES transactions(id) ON DELETE CASCADE,
                  FOREIGN KEY (prediction_id) REFERENCES prediction_history(id) ON DELETE CASCADE,
                  FOREIGN KEY (assigned_to_user_id) REFERENCES admin_users(id) ON DELETE SET NULL,
                  FOREIGN KEY (reviewed_by_user_id) REFERENCES admin_users(id) ON DELETE SET NULL
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  actor_user_id INTEGER NULL,
                  actor_username TEXT NULL,
                  action TEXT NOT NULL,
                  resource_type TEXT NULL,
                  resource_id TEXT NULL,
                  details_json TEXT NULL,
                  ip_address TEXT NULL,
                  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (actor_user_id) REFERENCES admin_users(id) ON DELETE SET NULL
                )
                """,
                """
                CREATE TABLE IF NOT EXISTS security_inspections (
                  id INTEGER PRIMARY KEY AUTOINCREMENT,
                  inspection_type TEXT NOT NULL,
                  target_summary TEXT NOT NULL,
                  safe_score REAL NOT NULL,
                  verdict TEXT NOT NULL,
                  violation_count INTEGER NOT NULL DEFAULT 0,
                  violations_json TEXT NOT NULL,
                  predicted_issues_json TEXT NOT NULL,
                  metadata_json TEXT NULL,
                  created_by_user_id INTEGER NULL,
                  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (created_by_user_id) REFERENCES admin_users(id) ON DELETE SET NULL
                )
                """,
            ]
            with self.connection() as conn:
                for stmt in ddl_statements:
                    conn.execute(stmt)
        else:
            schema_file = Path(__file__).resolve().parent.parent.parent / "db" / "schema.sql"
            sql_text = schema_file.read_text(encoding="utf-8")
            with self.connection() as conn:
                cur = conn.cursor()
                for stmt in sql_text.split(";"):
                    cleaned = stmt.strip()
                    if not cleaned or cleaned.upper().startswith(("CREATE DATABASE", "USE ")):
                        continue
                    cur.execute(cleaned)

    def seed_default_admin(self, username: str, email: str, password: str) -> None:
        existing = self.fetch_one(
            "SELECT id FROM admin_users WHERE username = ?", (username,)
        )
        if existing is None:
            self.execute(
                """
                INSERT INTO admin_users (username, email, password_hash, role, is_active)
                VALUES (?, ?, ?, 'admin', 1)
                """,
                (username, email, generate_password_hash(password)),
            )
