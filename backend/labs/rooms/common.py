"""Shared pieces for all room modes: the blueprint, friendly errors, tokens, ranking.

Each mode module (routes.py for competition, duel.py, ...) imports from here, never the
other way round, so there are no circular imports.
"""
import json
import random
import re

from flask import Blueprint, jsonify, request, session

from core.registry import load_ciphers

from . import db as store

blueprint = Blueprint("rooms", __name__, url_prefix="/api/rooms")

MODES = ("competition", "duel")   # exam is added in a later piece
MAX_PLAYERS = {"competition": 60, "duel": 2}
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I lookalikes
CODE_LENGTH = 6
MAX_ANSWER = 200
NAME_MAX = 20
TITLE_MAX = 60

# mode -> function(db, room) -> room : the mode's "lazy clock" (see refresh)
REFRESHERS: dict = {}


class Problem(Exception):
    """A friendly error: message for the student, HTTP status, short machine reason, and
    optional extra JSON fields (for example lockedUntil)."""

    def __init__(self, message, status=400, reason="invalid", **extra):
        super().__init__(message)
        self.message, self.status, self.reason, self.extra = message, status, reason, extra


@blueprint.errorhandler(Problem)
def _problem(e: Problem):
    return jsonify({"ok": False, "error": e.message, "reason": e.reason, **e.extra}), e.status


# ------------------------------------------------------------------ request ---
def body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def token() -> str:
    value = request.headers.get("X-Room-Token", "").strip()
    if not value:
        raise Problem("Missing token. Reload the page to join again.", 401, "no_token")
    return value


def _account_id():
    """The logged-in CipherLab account (core/auth keeps it in the signed session), or None."""
    user_id = session.get("user_id")
    return user_id if isinstance(user_id, int) else None


def _token_teacher(db):
    raw = request.headers.get("X-Room-Token", "").strip()
    if not raw:
        return None
    return db.execute("SELECT * FROM teachers WHERE token_hash = ?", (store.hash_token(raw),)).fetchone()


def teacher(db):
    """The caller as a room host. There is no professor check: anyone can host.

    Logged in: the host is the account, so its rooms and assignments work from any
    browser or device. The first time, rooms made as a guest in this browser move into
    the account. Guest: the host is this browser's X-Room-Token; a token that already
    belongs to an account is refused (after logging out, the browser gets a new one).
    """
    account = _account_id()
    by_token = _token_teacher(db)
    if account is not None:
        row = db.execute("SELECT * FROM teachers WHERE user_id = ?", (account,)).fetchone()
        if row is not None:
            return row
        if by_token is not None and by_token["user_id"] is None:
            db.execute("UPDATE teachers SET user_id = ? WHERE id = ?", (account, by_token["id"]))
            teacher_id = by_token["id"]
        else:
            teacher_id = db.execute(
                "INSERT INTO teachers (token_hash, user_id, created_at) VALUES (?, ?, ?)",
                (store.hash_token(store.new_token()), account, store.now_ms())).lastrowid
        return db.execute("SELECT * FROM teachers WHERE id = ?", (teacher_id,)).fetchone()
    token()  # a guest without a token gets the usual "Missing token" answer
    if by_token is None or by_token["user_id"] is not None:
        raise Problem("This browser's host id is not known to the server. Reload the page.",
                      403, "forbidden")
    return by_token


def _is_host(db, room):
    """Read-only version of teacher(): never creates or links anything."""
    account = _account_id()
    if account is not None:
        row = db.execute("SELECT id FROM teachers WHERE user_id = ?", (account,)).fetchone()
        if row is not None and row["id"] == room["teacher_id"]:
            return True
    t = _token_teacher(db)
    return t is not None and t["user_id"] is None and t["id"] == room["teacher_id"]


# -------------------------------------------------------------------- rooms ---
def clean_code(code) -> str:
    return re.sub(r"[\s-]", "", str(code)).upper()


def reload(db, room):
    return db.execute("SELECT * FROM rooms WHERE id = ?", (room["id"],)).fetchone()


def refresh(db, room):
    """Lazy clock: every request first brings the room up to date with the server time
    (time limit reached, countdown over, duel question timed out, ...)."""
    fn = REFRESHERS.get(room["mode"])
    return fn(db, room) if fn else room


def load_room(db, code):
    row = db.execute("SELECT * FROM rooms WHERE code = ?", (clean_code(code),)).fetchone()
    if row is None:
        raise Problem(f"There is no room with the code {clean_code(code)}. Check the code "
                      f"and try again.", 404, "not_found")
    return refresh(db, row)


def who(db, room):
    """('player', row) for a player, ('host', None) for whoever created the room, else 403.
    Players are checked first, so the host can also join their own room from another tab."""
    raw = request.headers.get("X-Room-Token", "").strip()
    if raw:
        p = db.execute("SELECT * FROM players WHERE token_hash = ? AND room_id = ?",
                       (store.hash_token(raw), room["id"])).fetchone()
        if p is not None:
            return "player", p
    if room["teacher_id"] is not None and _is_host(db, room):
        return "host", None
    token()  # no token and not the host: the usual "Missing token" answer
    raise Problem("You are not in this room any more (the professor may have removed you). "
                  "Join again with the code.", 403, "forbidden")


def require_host(db, room):
    role, _ = who(db, room)
    if role != "host":
        raise Problem("Only the person who created this room can do that.", 403, "forbidden")


def require_player(db, room):
    role, p = who(db, room)
    if role != "player":
        raise Problem("Only players can do that.", 403, "forbidden")
    return p


def settings(room) -> dict:
    return json.loads(room["settings"])


def end_room(db, room, at):
    db.execute("UPDATE rooms SET status = 'ended', ended_at = ? WHERE id = ?", (at, room["id"]))
    return reload(db, room)


def room_questions(db, room) -> list[dict]:
    rows = db.execute("SELECT data FROM questions WHERE room_id = ? AND round = ? ORDER BY idx",
                      (room["id"], room["round"])).fetchall()
    return [json.loads(r["data"]) for r in rows]


def store_questions(db, room, qs):
    db.executemany("INSERT INTO questions (room_id, round, idx, data) VALUES (?, ?, ?, ?)",
                   [(room["id"], room["round"], i, json.dumps(q)) for i, q in enumerate(qs)])


def new_code(db) -> str:
    rnd = random.SystemRandom()
    while True:
        code = "".join(rnd.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if db.execute("SELECT 1 FROM rooms WHERE code = ?", (code,)).fetchone() is None:
            return code


# --------------------------------------------------------------- validation ---
def as_int(value, name, low, high) -> int:
    try:
        number = int(value)
        if isinstance(value, bool) or float(value) != number:
            raise ValueError
    except (TypeError, ValueError):
        raise Problem(f"{name} must be a whole number from {low} to {high}.")
    if not low <= number <= high:
        raise Problem(f"{name} must be from {low} to {high} (you entered {number}).")
    return number


def clean_name(raw) -> str:
    name = " ".join(str(raw or "").split())
    if not name:
        raise Problem("Type a display name.")
    if len(name) > NAME_MAX:
        raise Problem(f"Your name can be at most {NAME_MAX} characters.")
    if any(not ch.isprintable() for ch in name):
        raise Problem("Your name contains characters that cannot be shown.")
    return name


def clean_title(raw, default) -> str:
    title = " ".join(str(raw or "").split()) or default
    if len(title) > TITLE_MAX:
        raise Problem(f"The title can be at most {TITLE_MAX} characters.")
    return title


def clean_ciphers(chosen) -> list[str]:
    known = load_ciphers()
    if not isinstance(chosen, list) or not chosen:
        raise Problem("Choose at least one cipher.")
    unknown = [str(c) for c in chosen if c not in known]
    if unknown:
        raise Problem(f"Unknown cipher(s): {', '.join(unknown)}.")
    return list(dict.fromkeys(chosen))


def question_index(raw) -> int:
    if not isinstance(raw, int) or isinstance(raw, bool):
        raise Problem("Missing question number.")
    return raw


def clean_answer(given) -> str:
    if not isinstance(given, str) or not given.strip():
        raise Problem("Type an answer first.")
    if len(given) > MAX_ANSWER:
        raise Problem(f"Answers can be at most {MAX_ANSWER} characters.")
    return given


def add_player(db, room, name) -> dict:
    """Insert a player after the usual checks; returns the join response (with the token)."""
    if room["status"] == "ended":
        raise Problem("This room has already ended.", 409, "ended")
    if room["status"] != "lobby":
        raise Problem("This game has already started, so nobody can join any more.", 409, "started")
    n = db.execute("SELECT COUNT(*) FROM players WHERE room_id = ?", (room["id"],)).fetchone()[0]
    if n >= MAX_PLAYERS[room["mode"]]:
        message = ("This duel already has two players." if room["mode"] == "duel"
                   else "This room is full.")
        raise Problem(message, 409, "full")
    if db.execute("SELECT 1 FROM players WHERE room_id = ? AND name = ?", (room["id"], name)).fetchone():
        raise Problem(f"Someone in this room is already called {name}. Pick another name.",
                      409, "name_taken")
    secret = store.new_token()
    cur = db.execute("INSERT INTO players (room_id, name, token_hash, joined_at) VALUES (?, ?, ?, ?)",
                     (room["id"], name, store.hash_token(secret), store.now_ms()))
    return {"ok": True, "token": secret, "playerId": cur.lastrowid, "name": name,
            "code": room["code"], "mode": room["mode"]}


# ------------------------------------------------------------------ ranking ---
def rank(stats: list[dict]) -> list[dict]:
    """Most correct answers first; ties broken by lowest total time. Players with the same
    score and the same time share a rank. Each item needs 'correct', 'timeMs', 'name'."""
    ordered = sorted(stats, key=lambda s: (-s["correct"], s["timeMs"], s["name"].lower()))
    result, previous = [], None
    for position, s in enumerate(ordered, start=1):
        key = (s["correct"], s["timeMs"])
        rank_no = result[-1]["rank"] if key == previous else position
        result.append({**s, "rank": rank_no})
        previous = key
    return result


def leaderboard(db, room, players, count):
    rows = db.execute(
        "SELECT a.player_id, COUNT(*) AS answered, COALESCE(SUM(a.correct), 0) AS correct, "
        "COALESCE(SUM(a.time_ms), 0) AS time_ms FROM answers a JOIN players p ON p.id = a.player_id "
        "WHERE p.room_id = ? AND a.round = ? GROUP BY a.player_id", (room["id"], room["round"])).fetchall()
    by_player = {r["player_id"]: r for r in rows}
    stats = []
    for p in players:
        r = by_player.get(p["id"])
        answered = r["answered"] if r else 0
        stats.append({"id": p["id"], "name": p["name"], "correct": r["correct"] if r else 0,
                      "answered": answered, "timeMs": r["time_ms"] if r else 0,
                      "finished": count > 0 and answered >= count})
    return rank(stats)
