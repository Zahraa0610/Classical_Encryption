"""SQLite storage for rooms. One file owned by this package (git-ignored: *.sqlite3).

Every request opens its own connection and runs inside one IMMEDIATE transaction, so two
players answering at the same moment can never both win the same thing. Tests point the
package at a temporary file with  app.config["ROOMS_DB"] = path.
"""
import hashlib
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager

from flask import current_app

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rooms.sqlite3")

SCHEMA = """
CREATE TABLE IF NOT EXISTS teachers (
    id          INTEGER PRIMARY KEY,
    token_hash  TEXT NOT NULL UNIQUE,
    user_id     INTEGER UNIQUE,                  -- the logged-in account hosting as this teacher
    created_at  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS rooms (
    id            INTEGER PRIMARY KEY,
    code          TEXT NOT NULL UNIQUE,
    mode          TEXT NOT NULL,
    title         TEXT NOT NULL,
    teacher_id    INTEGER REFERENCES teachers(id),
    status        TEXT NOT NULL DEFAULT 'lobby',   -- lobby | countdown | running | ended
    settings      TEXT NOT NULL,                   -- JSON: ciphers, count, timeLimitS, questionTimeS
    round         INTEGER NOT NULL DEFAULT 0,
    created_at    INTEGER NOT NULL,
    starts_at     INTEGER,
    ends_at       INTEGER,
    ended_at      INTEGER,
    current_q     INTEGER NOT NULL DEFAULT 0,      -- duel only
    q_started_at  INTEGER                          -- duel only
);
CREATE TABLE IF NOT EXISTS questions (
    room_id           INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    round             INTEGER NOT NULL,
    idx               INTEGER NOT NULL,
    data              TEXT NOT NULL,               -- JSON incl. the answer: never sent as-is
    winner_player_id  INTEGER,                     -- duel only
    opened_at         INTEGER,                     -- duel only
    closed_at         INTEGER,                     -- duel only
    PRIMARY KEY (room_id, round, idx)
);
CREATE TABLE IF NOT EXISTS players (
    id                  INTEGER PRIMARY KEY,
    room_id             INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    name                TEXT NOT NULL COLLATE NOCASE,
    token_hash          TEXT NOT NULL UNIQUE,
    joined_at           INTEGER NOT NULL,
    ready               INTEGER NOT NULL DEFAULT 0,
    current_idx         INTEGER NOT NULL DEFAULT 0,
    current_started_at  INTEGER,
    submitted_at        INTEGER,
    locked_until        INTEGER NOT NULL DEFAULT 0,
    typing_answer_at    INTEGER NOT NULL DEFAULT 0,
    typing_chat_at      INTEGER NOT NULL DEFAULT 0,
    last_chat_at        INTEGER NOT NULL DEFAULT 0,
    UNIQUE (room_id, name)
);
CREATE TABLE IF NOT EXISTS answers (
    player_id    INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    round        INTEGER NOT NULL,
    idx          INTEGER NOT NULL,
    given        TEXT NOT NULL,
    correct      INTEGER NOT NULL,
    time_ms      INTEGER NOT NULL,
    answered_at  INTEGER NOT NULL,
    PRIMARY KEY (player_id, round, idx)
);
CREATE TABLE IF NOT EXISTS messages (
    id          INTEGER PRIMARY KEY,
    room_id     INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    player_id   INTEGER,
    text        TEXT NOT NULL,
    created_at  INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS assignments (
    id          INTEGER PRIMARY KEY,
    teacher_id  INTEGER NOT NULL REFERENCES teachers(id),
    title       TEXT NOT NULL,
    settings    TEXT NOT NULL,
    questions   TEXT NOT NULL,
    saved       INTEGER NOT NULL DEFAULT 0,
    created_at  INTEGER NOT NULL,
    updated_at  INTEGER NOT NULL
);
"""

_ready_paths: set[str] = set()


def now_ms() -> int:
    """The server clock. Every timing decision goes through here (tests replace it)."""
    return int(time.time() * 1000)


def new_token() -> str:
    return secrets.token_urlsafe(24)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _path() -> str:
    try:
        return current_app.config.get("ROOMS_DB", DEFAULT_PATH)
    except RuntimeError:  # outside a Flask app (scripts)
        return DEFAULT_PATH


def _migrate(conn):
    """Add columns that were introduced after a database file was first created."""
    columns = {row[1] for row in conn.execute("PRAGMA table_info(questions)")}
    if "opened_at" not in columns:
        conn.execute("ALTER TABLE questions ADD COLUMN opened_at INTEGER")
    teacher_columns = {row[1] for row in conn.execute("PRAGMA table_info(teachers)")}
    if "user_id" not in teacher_columns:
        conn.execute("ALTER TABLE teachers ADD COLUMN user_id INTEGER")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS teachers_user_id ON teachers(user_id)")


@contextmanager
def transaction():
    """Yield a connection inside one write transaction; commit on success, roll back on error."""
    path = _path()
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        if path not in _ready_paths:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(SCHEMA)
            _migrate(conn)
            _ready_paths.add(path)
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
    finally:
        conn.close()
