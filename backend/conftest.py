"""Shared pytest setup: every test uses its own throwaway accounts/attempts database."""
import pytest


@pytest.fixture(autouse=True)
def _cipherlab_db(tmp_path, monkeypatch):
    monkeypatch.setenv("CIPHERLAB_DB", str(tmp_path / "cipherlab.sqlite3"))
