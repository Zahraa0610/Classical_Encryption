"""Accounts: sign up (with an emailed 6-digit code), log in, log out, who am I, and
"continue as guest".

The login lives in the signed Flask session cookie. Passwords are hashed with
werkzeug.security and are never stored, returned or logged in plain text.
Sign up is two steps: /signup stores the details in pending_signups and emails a
code; /verify checks it and only then creates the user. Unconfirmed (e.g. fake)
addresses never become accounts and are purged after PENDING_MAX_AGE.
Visitors without an account are guests: they get a random session-only id, so the
demo never gets blocked and every guest only sees their own attempts.
"""
import hashlib
import hmac
import re
import secrets

from flask import Blueprint, current_app, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from core import db, mailer

auth = Blueprint("auth", __name__, url_prefix="/api/auth")

THEMES = ("light", "dark")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ALLOWED_EMAIL_DOMAIN = "mail.aub.edu"  # only AUB student addresses can sign up
NAME_MAX, EMAIL_MAX, PASSWORD_MIN, PASSWORD_MAX = 60, 120, 8, 200
CODE_TTL_MS = 15 * 60_000             # a code works for 15 minutes
RESEND_COOLDOWN_MS = 60_000           # at most one email per minute per address
MAX_CODE_ATTEMPTS = 5                 # wrong guesses before a new code is needed
PENDING_MAX_AGE_MS = 24 * 3_600_000   # unverified sign-ups are deleted after a day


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
    pending = _pending_row(conn)
    return {"ok": True, "user": None, "guest": True, "theme": session.get("theme"),
            "pendingEmail": pending["email"] if pending else None}


def _bad(message, status=400):
    return jsonify({"ok": False, "error": message}), status


# -------------------------------------------------------- email verification ---
def _new_code() -> str:
    return f"{secrets.randbelow(10 ** 6):06d}"


def _code_hash(email: str, code: str) -> str:
    """Keyed hash, so a leaked database does not reveal (or let anyone brute-force) codes."""
    key = current_app.config["SECRET_KEY"]
    key = key.encode() if isinstance(key, str) else key
    return hmac.new(key, f"{email}:{code}".encode(), hashlib.sha256).hexdigest()


def _purge_stale(conn, now: int):
    conn.execute("DELETE FROM pending_signups WHERE created_at < ?", (now - PENDING_MAX_AGE_MS,))


def _pending_row(conn):
    """This browser's pending sign-up. The nonce in the session must match the row, so
    someone who re-signs-up with your email cannot finish (or hijack) your sign-up."""
    pending = session.get("pending_signup")
    if not isinstance(pending, dict):
        return None
    row = conn.execute("SELECT * FROM pending_signups WHERE email = ? AND nonce = ?",
                       (pending.get("email"), pending.get("nonce"))).fetchone()
    if row is None or db.now_ms() - row["created_at"] > PENDING_MAX_AGE_MS:
        session.pop("pending_signup", None)
        return None
    return row


def _resend_wait(last_sent_at: int, now: int) -> int:
    """Seconds until another code may be sent (0 = now)."""
    return max(0, -(-(last_sent_at + RESEND_COOLDOWN_MS - now) // 1000))


def _wait(seconds: int):
    return jsonify({"ok": False, "retryIn": seconds,
                    "error": f"Please wait {seconds} s before requesting another code."}), 429


def _send_code(email: str, name: str, code: str, undo_signup: bool = False):
    try:
        mailer.send_verification_code(email, name, code, CODE_TTL_MS // 60_000)
    except mailer.MailError:
        if undo_signup:  # nothing was sent: let them fix the address and retry right away
            with db.connect() as conn:
                conn.execute("DELETE FROM pending_signups WHERE email = ?", (email,))
            session.pop("pending_signup", None)
        return _bad("We could not send the verification email. Check the address and try again later.", 502)
    return jsonify({"ok": True, "pending": True, "email": email,
                    "resendIn": RESEND_COOLDOWN_MS // 1000, "expiresIn": CODE_TTL_MS // 1000})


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
    """Step 1 of sign up: validate, park the details in pending_signups and email a code.
    No account exists (and nobody is logged in) until /verify confirms the code."""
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
    now = db.now_ms()
    code, nonce = _new_code(), secrets.token_urlsafe(16)
    with db.connect() as conn:
        _purge_stale(conn, now)
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            return _bad("An account with this email already exists. Log in instead.", 409)
        old = conn.execute("SELECT last_sent_at FROM pending_signups WHERE email = ?", (email,)).fetchone()
        if old and (wait := _resend_wait(old["last_sent_at"], now)):
            return _wait(wait)
        conn.execute("DELETE FROM pending_signups WHERE email = ?", (email,))
        conn.execute(
            "INSERT INTO pending_signups (name, email, password_hash, theme, nonce, code_hash, attempts,"
            " expires_at, last_sent_at, created_at) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?)",
            (name, email, generate_password_hash(password), theme, nonce, _code_hash(email, code),
             now + CODE_TTL_MS, now, now))
    session["pending_signup"] = {"email": email, "nonce": nonce}
    return _send_code(email, name, code, undo_signup=True)


@auth.post("/verify")
def verify():
    """Step 2 of sign up: check the emailed code, then create the account and log in."""
    code = _text(_body().get("code")).replace(" ", "")
    if not re.fullmatch(r"\d{6}", code):
        return _bad("Enter the 6-digit code from the email.")
    now = db.now_ms()
    with db.connect() as conn:
        row = _pending_row(conn)
        if row is None:
            return _bad("No sign-up is waiting for a code here. Sign up again.", 404)
        if row["attempts"] >= MAX_CODE_ATTEMPTS:
            return _bad("Too many wrong codes. Send a new code.", 429)
        if now > row["expires_at"]:
            return _bad("This code has expired. Send a new code.", 410)
        if not hmac.compare_digest(row["code_hash"], _code_hash(row["email"], code)):
            conn.execute("UPDATE pending_signups SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
            left = MAX_CODE_ATTEMPTS - row["attempts"] - 1
            return _bad(f"Wrong code. {left} {'try' if left == 1 else 'tries'} left." if left
                        else "Too many wrong codes. Send a new code.", 400 if left else 429)
        conn.execute("DELETE FROM pending_signups WHERE id = ?", (row["id"],))
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (row["email"],)).fetchone():
            session.pop("pending_signup", None)
            return _bad("An account with this email already exists. Log in instead.", 409)
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, theme, created_at) VALUES (?, ?, ?, ?, ?)",
            (row["name"], row["email"], row["password_hash"], row["theme"], now))
        _login(conn, cur.lastrowid)
        return jsonify(_me(conn))


@auth.post("/resend")
def resend():
    """Email a fresh code (the old one stops working); limited to one per RESEND_COOLDOWN."""
    now = db.now_ms()
    code = _new_code()
    with db.connect() as conn:
        row = _pending_row(conn)
        if row is None:
            return _bad("No sign-up is waiting for a code here. Sign up again.", 404)
        if wait := _resend_wait(row["last_sent_at"], now):
            return _wait(wait)
        conn.execute(
            "UPDATE pending_signups SET code_hash = ?, attempts = 0, expires_at = ?, last_sent_at = ? WHERE id = ?",
            (_code_hash(row["email"], code), now + CODE_TTL_MS, now, row["id"]))
        email, name = row["email"], row["name"]
    return _send_code(email, name, code)


@auth.post("/cancel-signup")
def cancel_signup():
    """'Use a different email': forget this browser's pending sign-up."""
    with db.connect() as conn:
        row = _pending_row(conn)
        if row is not None:
            conn.execute("DELETE FROM pending_signups WHERE id = ?", (row["id"],))
        session.pop("pending_signup", None)
        return jsonify(_me(conn))


@auth.post("/login")
def login():
    data = _body()
    email, password = _text(data.get("email")).lower(), data.get("password")
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row is None and isinstance(password, str):
            # Signed up but never entered the code: the right password resumes verification.
            pending = conn.execute("SELECT * FROM pending_signups WHERE email = ?", (email,)).fetchone()
            if pending and db.now_ms() - pending["created_at"] <= PENDING_MAX_AGE_MS \
                    and check_password_hash(pending["password_hash"], password):
                session["pending_signup"] = {"email": pending["email"], "nonce": pending["nonce"]}
                return jsonify({"ok": False, "needsVerification": True, "email": pending["email"],
                                "resendIn": _resend_wait(pending["last_sent_at"], db.now_ms()),
                                "error": "Verify your email first: enter the code we sent you."}), 403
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
