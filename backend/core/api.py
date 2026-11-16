"""Generic API built from the registry. Cipher authors get these endpoints for free."""
from flask import Blueprint, jsonify, request

from core.registry import load_ciphers
from core.types import InvalidKey

api = Blueprint("api", __name__, url_prefix="/api")

# STARTER: attempts are kept in memory and belong to one anonymous guest.
# Student 1 replaces this with SQLite + real accounts, keeping the same JSON shape.
_attempts: list[dict] = []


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


@api.post("/attempts")
def save_attempt():
    body = request.get_json(silent=True) or {}
    attempt = {k: body.get(k) for k in ("mode", "cipherId", "correct", "total", "timeMs")}
    attempt["id"] = len(_attempts) + 1
    _attempts.append(attempt)
    return jsonify({"ok": True, "attempt": attempt})


@api.get("/attempts")
def list_attempts():
    return jsonify(_attempts)
