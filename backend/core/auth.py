"""Accounts: sign up, log in, log out, who am I, and "continue as guest".

The login lives in the signed Flask session cookie. Passwords are hashed with
werkzeug.security and are never stored, returned or logged in plain text.
Visitors without an account are guests: they get a random session-only id, so the
demo never gets blocked and every guest only sees their own attempts.
"""
import re
import secrets

from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from core import db

auth = Blueprint("auth", __name__, url_prefix="/api/auth")

THEMES = ("light", "dark")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ALLOWED_EMAIL_DOMAIN = "mail.aub.edu"  # only AUB student addresses can sign up
NAME_MAX, EMAIL_MAX, PASSWORD_MIN, PASSWORD_MAX = 60, 120, 8, 200


# ------------------------------------------------------------------ identity ---
def current_user(conn):
    """The logged-in user row, or None (also clears a session whose user is gone)."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if row is None:
        session.pop("user_id", None)
    return row


def guest_id() -> str:
    """The session's guest id, created on first use."""
    if "guest_id" not in session:
        session["guest_id"] = secrets.token_urlsafe(16)
    return session["guest_id"]


def owner(conn) -> str:
    """Who attempts belong to: 'user:<id>' for accounts, 'guest:<id>' otherwise."""
    user = current_user(conn)
    return f"user:{user['id']}" if user else f"guest:{guest_id()}"


def _public(user) -> dict:
    return {"id": user["id"], "name": user["name"], "email": user["email"], "theme": user["theme"]}


def _me(conn):
    user = current_user(conn)
    if user:
        return {"ok": True, "user": _public(user), "guest": False, "theme": user["theme"]}
    guest_id()
    return {"ok": True, "user": None, "guest": True, "theme": session.get("theme")}


def _bad(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def _body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


def _login(conn, user_id: int):
    """Start a logged-in session and move the guest's attempts to the account."""
    guest = session.get("guest_id")
    if guest:
        conn.execute("UPDATE attempts SET owner = ? WHERE owner = ?", (f"user:{user_id}", f"guest:{guest}"))
    session.clear()
    session.permanent = True
    session["user_id"] = user_id


# ----------------------------------------------------------------- endpoints ---
@auth.get("/me")
def me():
    with db.connect() as conn:
        return jsonify(_me(conn))


@auth.post("/signup")
def signup():
    data = _body()
    name, email, password = _text(data.get("name")), _text(data.get("email")).lower(), data.get("password")
    if not 1 <= len(name) <= NAME_MAX:
        return _bad(f"Enter a name of 1 to {NAME_MAX} characters.")
    if len(email) > EMAIL_MAX or not EMAIL_RE.match(email):
        return _bad("Enter a valid email address.")
    if email.rsplit("@", 1)[1] != ALLOWED_EMAIL_DOMAIN:
        return _bad(f"Sign up with your AUB email address (ending in @{ALLOWED_EMAIL_DOMAIN}).")
    if not isinstance(password, str) or not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        return _bad(f"Use a password of at least {PASSWORD_MIN} characters.")
    theme = session.get("theme") if session.get("theme") in THEMES else "dark"
    with db.connect() as conn:
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            return _bad("An account with this email already exists. Log in instead.", 409)
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, theme, created_at) VALUES (?, ?, ?, ?, ?)",
            (name, email, generate_password_hash(password), theme, db.now_ms()))
        _login(conn, cur.lastrowid)
        return jsonify(_me(conn))


@auth.post("/login")
def login():
    data = _body()
    email, password = _text(data.get("email")).lower(), data.get("password")
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row is None or not isinstance(password, str) or not check_password_hash(row["password_hash"], password):
            return _bad("Wrong email or password.", 401)
        _login(conn, row["id"])
        return jsonify(_me(conn))


@auth.post("/logout")
def logout():
    theme = session.get("theme")
    session.clear()
    if theme in THEMES:
        session["theme"] = theme
    with db.connect() as conn:
        return jsonify(_me(conn))


@auth.post("/guest")
def continue_as_guest():
    """Continue as a guest: leaves an account if logged in, keeps an existing guest session."""
    if session.get("user_id") is not None:
        return logout()
    with db.connect() as conn:
        return jsonify(_me(conn))


@auth.post("/theme")
def save_theme():
    theme = _body().get("theme")
    if theme not in THEMES:
        return _bad("Theme must be 'light' or 'dark'.")
    with db.connect() as conn:
        user = current_user(conn)
        if user:
            conn.execute("UPDATE users SET theme = ? WHERE id = ?", (theme, user["id"]))
        else:
            session["theme"] = theme
        return jsonify(_me(conn))
