"""SQLite storage for accounts and training attempts (git-ignored: *.sqlite3).

The file lives in backend/instance/ by default. Override it with the CIPHERLAB_DB
environment variable or app.config["CIPHERLAB_DB"] (the tests use a temporary file).
"""
import os
import sqlite3
import time
from contextlib import contextmanager

from flask import current_app

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id             INTEGER PRIMARY KEY,
    name           TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash  TEXT NOT NULL,
    theme          TEXT NOT NULL DEFAULT 'dark',
    created_at     INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
    id          INTEGER PRIMARY KEY,
    owner       TEXT NOT NULL,            -- 'user:<id>' or 'guest:<random id>'
    mode        TEXT NOT NULL,
    cipher_id   TEXT NOT NULL,
    correct     INTEGER NOT NULL,
    total       INTEGER NOT NULL,
    time_ms     INTEGER NOT NULL,
    created_at  INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS attempts_owner ON attempts (owner, id);
-- Sign-ups waiting for their emailed 6-digit code. A row only becomes a real user
-- after the code is confirmed, so fake addresses never reach the users table.
CREATE TABLE IF NOT EXISTS pending_signups (
    id             INTEGER PRIMARY KEY,
    name           TEXT NOT NULL,
    email          TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash  TEXT NOT NULL,
    theme          TEXT NOT NULL DEFAULT 'dark',
    nonce          TEXT NOT NULL,         -- ties the row to the browser session that created it
    code_hash      TEXT NOT NULL,         -- HMAC of the code, never the code itself
    attempts       INTEGER NOT NULL DEFAULT 0,
    expires_at     INTEGER NOT NULL,
    last_sent_at   INTEGER NOT NULL,
    created_at     INTEGER NOT NULL
);
"""

_ready_paths: set[str] = set()


def now_ms() -> int:
    return int(time.time() * 1000)


def _path() -> str:
    return current_app.config["CIPHERLAB_DB"]


@contextmanager
def connect():
    """One connection per request; commits on success, rolls back on error."""
    path = _path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        if path not in _ready_paths:
            conn.executescript(SCHEMA)
            _ready_paths.add(path)
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()
