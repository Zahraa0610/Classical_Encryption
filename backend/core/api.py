"""Generic API built from the registry. Cipher authors get these endpoints for free."""
from flask import Blueprint, jsonify, request

from core import db
from core.auth import owner
from core.registry import load_ciphers
from core.types import InvalidKey

api = Blueprint("api", __name__, url_prefix="/api")

# Attempts are stored in SQLite (core/db.py), scoped to the logged-in user or, for
# guests, to a session-only guest id. The JSON shape is the same as the starter kit.
ATTEMPT_MODES = ("practice", "speedtest")


def _cipher(cipher_id):
    return load_ciphers().get(cipher_id)


def _bad(message, status=400):
    return jsonify({"ok": False, "error": message}), status


@api.get("/ciphers")
def list_ciphers():
    return jsonify([{"id": c.id, "name": c.name, "summary": c.summary} for c in load_ciphers().values()])


@api.get("/ciphers/<cipher_id>/random-key")
def random_key(cipher_id):
    c = _cipher(cipher_id)
    return jsonify({"key": c.random_key()}) if c else _bad("Unknown cipher", 404)


@api.post("/ciphers/<cipher_id>/validate")
def validate(cipher_id):
    c = _cipher(cipher_id)
    if not c:
        return _bad("Unknown cipher", 404)
    try:
        key = c.validate_key((request.get_json(silent=True) or {}).get("key"))
    except InvalidKey as e:
        return _bad(str(e))
    return jsonify({"ok": True, "details": c.details(key)})


def _run(cipher_id, direction):
    c = _cipher(cipher_id)
    if not c:
        return _bad("Unknown cipher", 404)
    body = request.get_json(silent=True) or {}
    try:
        key = c.validate_key(body.get("key"))
    except InvalidKey as e:
        return _bad(str(e))
    result = getattr(c, direction)(str(body.get("text", "")), key)
    return jsonify({"ok": True, **result.to_json(), "details": c.details(key)})


@api.post("/ciphers/<cipher_id>/encrypt")
def encrypt(cipher_id):
    return _run(cipher_id, "encrypt")


@api.post("/ciphers/<cipher_id>/decrypt")
def decrypt(cipher_id):
    return _run(cipher_id, "decrypt")


def _count(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0 or value > 10 ** 9:
        raise InvalidKey(f"{label} must be a whole number of at least 0.")
    return int(value)


def _attempt_json(row) -> dict:
    return {"id": row["id"], "mode": row["mode"], "cipherId": row["cipher_id"],
            "correct": row["correct"], "total": row["total"], "timeMs": row["time_ms"]}


@api.post("/attempts")
def save_attempt():
    body = request.get_json(silent=True)
    body = body if isinstance(body, dict) else {}
    mode, cipher_id = body.get("mode"), body.get("cipherId")
    if mode not in ATTEMPT_MODES:
        return _bad(f"mode must be one of: {', '.join(ATTEMPT_MODES)}.")
    if not isinstance(cipher_id, str) or not 1 <= len(cipher_id) <= 40:
        return _bad("cipherId must be a cipher id.")
    try:
        correct = _count(body.get("correct"), "correct")
        total = _count(body.get("total"), "total")
        time_ms = _count(body.get("timeMs"), "timeMs")
    except InvalidKey as e:
        return _bad(str(e))
    if correct > total:
        return _bad("correct cannot be larger than total.")
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO attempts (owner, mode, cipher_id, correct, total, time_ms, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (owner(conn), mode, cipher_id, correct, total, time_ms, db.now_ms()))
        row = conn.execute("SELECT * FROM attempts WHERE id = ?", (cur.lastrowid,)).fetchone()
        return jsonify({"ok": True, "attempt": _attempt_json(row)})


@api.get("/attempts")
def list_attempts():
    """Only the current user's (or this guest session's) attempts, oldest first."""
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM attempts WHERE owner = ? ORDER BY id", (owner(conn),)).fetchall()
        return jsonify([_attempt_json(r) for r in rows])
