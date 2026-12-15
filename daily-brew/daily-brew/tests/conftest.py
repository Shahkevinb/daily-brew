"""Shared pytest fixtures for Daily Brew tests."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app import create_app
from scripts.initialize_db import initialize_database


@pytest.fixture()
def temp_db(tmp_path: Path) -> Path:
    """Create a fresh SQLite database populated from synthetic CSVs for isolated tests."""
    db_file = tmp_path / "test_daily_brew.db"
    initialize_database(db_path=db_file, regenerate_csvs=False)
    return db_file


@pytest.fixture()
def client(tmp_path: Path, monkeypatch):
    """Flask test client wired to an isolated temporary SQLite database."""
    db_file = tmp_path / "flask_test.db"
    initialize_database(db_path=db_file, regenerate_csvs=False)
    monkeypatch.setenv("DATABASE_PATH", str(db_file))
    test_app = create_app({"TESTING": True, "DATABASE_PATH": str(db_file)})
    with test_app.test_client() as test_client:
        yield test_client
