"""SQLite database connection and initialization helpers."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_db_path(db_path: Path | str | None = None) -> Path:
    """Resolve SQLite database path from explicit argument, env var, or default."""
    if db_path is not None:
        return Path(db_path)
    env_path = os.getenv("DATABASE_PATH", "").strip()
    if env_path:
        p = Path(env_path)
        return p if p.is_absolute() else BASE_DIR / p
    return BASE_DIR / "database" / "daily_brew.db"


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a configured SQLite connection and always close it on context exit."""
    resolved = get_db_path(db_path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(resolved), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str | None = None) -> Path:
    """Create tables and indexes idempotently from schema.sql."""
    resolved = get_db_path(db_path)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection(resolved) as conn:
        conn.executescript(schema_sql)
        conn.commit()
    return resolved
