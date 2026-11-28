import pytest

from app import create_app
from core import auth as auth_module
from core import db, mailer


@pytest.fixture
def client():
    return create_app().test_client()


def attempt(correct=2, total=3, cipher="caesar"):
    return {"mode": "practice", "cipherId": cipher, "correct": correct, "total": total, "timeMs": 1200}


def sign_up(client, outbox, name="A", email="a@mail.aub.edu", password="longenough"):
    """Full two-step sign up: request a code, then enter it."""
    r = client.post("/api/auth/signup", json={"name": name, "email": email, "password": password})
    assert r.status_code == 200 and r.get_json()["pending"], r.get_json()
    return client.post("/api/auth/verify", json={"code": outbox[-1]["code"]})


def wrong(code):
    return f"{(int(code) + 1) % 10 ** 6:06d}"


def test_guest_can_save_and_only_sees_own_attempts(client):
    me = client.get("/api/auth/me").get_json()
    assert me["ok"] and me["guest"] and me["user"] is None
    r = client.post("/api/attempts", json=attempt()).get_json()
    assert r["ok"] and set(r["attempt"]) == {"id", "mode", "cipherId", "correct", "total", "timeMs"}
    assert [a["correct"] for a in client.get("/api/attempts").get_json()] == [2]
    other = create_app().test_client()  # a second browser = a different guest
    assert other.get("/api/attempts").get_json() == []


def test_signup_logout_login_keeps_attempts_and_theme(client, outbox):
    client.post("/api/attempts", json=attempt(1, 1))  # guest progress moves to the new account
    r = sign_up(client, outbox, "Lina", "Lina@Mail.AUB.edu", "secret123")
    data = r.get_json()
    assert r.status_code == 200 and data["user"]["email"] == "lina@mail.aub.edu" and not data["guest"]
    assert "password" not in str(data) and "hash" not in str(data)
    client.post("/api/attempts", json=attempt(3, 4))
    client.post("/api/auth/theme", json={"theme": "light"})
    assert len(client.get("/api/attempts").get_json()) == 2

    out = client.post("/api/auth/logout").get_json()
    assert out["guest"] and client.get("/api/attempts").get_json() == []

    bad = client.post("/api/auth/login", json={"email": "lina@mail.aub.edu", "password": "wrong-pass"})
    assert bad.status_code == 401 and bad.get_json()["ok"] is False
    back = client.post("/api/auth/login", json={"email": "LINA@mail.aub.edu", "password": "secret123"}).get_json()
    assert back["user"]["name"] == "Lina" and back["theme"] == "light"
    assert [a["correct"] for a in client.get("/api/attempts").get_json()] == [1, 3]


def test_signup_only_creates_user_after_code(client, outbox):
    app = create_app()
    c = app.test_client()
    r = c.post("/api/auth/signup", json={"name": "A", "email": "fake@mail.aub.edu", "password": "longenough"})
    data = r.get_json()
    assert r.status_code == 200 and data["pending"] and data["email"] == "fake@mail.aub.edu"
    assert outbox[-1]["to"] == "fake@mail.aub.edu" and len(outbox[-1]["code"]) == 6
    me = c.get("/api/auth/me").get_json()
    assert me["guest"] and me["pendingEmail"] == "fake@mail.aub.edu"
    with app.app_context(), db.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        stored = conn.execute("SELECT code_hash FROM pending_signups").fetchone()[0]
    assert outbox[-1]["code"] not in stored
    # Not verified yet: logging in only offers to resume verification.
    r = c.post("/api/auth/login", json={"email": "fake@mail.aub.edu", "password": "longenough"})
    assert r.status_code == 403 and r.get_json()["needsVerification"]
    assert c.post("/api/auth/login", json={"email": "fake@mail.aub.edu", "password": "nope-nope"}).status_code == 401


def test_password_is_hashed(outbox):
    app = create_app()
    c = app.test_client()
    sign_up(c, outbox, password="plaintext-pw")
    with app.app_context(), db.connect() as conn:
        stored = conn.execute("SELECT password_hash FROM users").fetchone()[0]
        assert conn.execute("SELECT COUNT(*) FROM pending_signups").fetchone()[0] == 0
    assert "plaintext-pw" not in stored and stored.startswith(("scrypt:", "pbkdf2:"))


@pytest.mark.parametrize("body", [
    {"name": "", "email": "a@mail.aub.edu", "password": "longenough"},
    {"name": "A", "email": "not-an-email", "password": "longenough"},
    {"name": "A", "email": "a@mail.aub.edu", "password": "short"},
    {"name": "A", "email": "a@mail.aub.edu"},
])
def test_signup_validation(client, outbox, body):
    r = client.post("/api/auth/signup", json=body)
    assert r.status_code == 400 and r.get_json()["ok"] is False and outbox == []


def test_duplicate_email(client, outbox):
    assert sign_up(client, outbox).status_code == 200
    body = {"name": "A", "email": "a@mail.aub.edu", "password": "longenough"}
    assert create_app().test_client().post("/api/auth/signup", json=body).status_code == 409


def test_wrong_code_and_attempt_limit(client, outbox):
    client.post("/api/auth/signup", json={"name": "A", "email": "a@mail.aub.edu", "password": "longenough"})
    code = outbox[-1]["code"]
    assert client.post("/api/auth/verify", json={"code": "12ab"}).status_code == 400
    for left in range(auth_module.MAX_CODE_ATTEMPTS - 1, 0, -1):
        r = client.post("/api/auth/verify", json={"code": wrong(code)})
        assert r.status_code == 400 and f"{left} tr" in r.get_json()["error"]
    assert client.post("/api/auth/verify", json={"code": wrong(code)}).status_code == 429
    # Locked: even the right code fails until a new one is sent.
    assert client.post("/api/auth/verify", json={"code": code}).status_code == 429


def test_resend_cooldown_and_new_code(client, outbox, monkeypatch):
    client.post("/api/auth/signup", json={"name": "A", "email": "a@mail.aub.edu", "password": "longenough"})
    first = outbox[-1]["code"]
    r = client.post("/api/auth/resend")
    assert r.status_code == 429 and r.get_json()["retryIn"] > 0 and len(outbox) == 1
    now = db.now_ms()
    monkeypatch.setattr(db, "now_ms", lambda: now + auth_module.RESEND_COOLDOWN_MS + 1)
    assert client.post("/api/auth/resend").status_code == 200 and len(outbox) == 2
    second = outbox[-1]["code"]
    if first != second:
        assert client.post("/api/auth/verify", json={"code": first}).status_code == 400
    assert client.post("/api/auth/verify", json={"code": second}).get_json()["user"]["email"] == "a@mail.aub.edu"


def test_expired_code(client, outbox, monkeypatch):
    client.post("/api/auth/signup", json={"name": "A", "email": "a@mail.aub.edu", "password": "longenough"})
    now = db.now_ms()
    monkeypatch.setattr(db, "now_ms", lambda: now + auth_module.CODE_TTL_MS + 1)
    assert client.post("/api/auth/verify", json={"code": outbox[-1]["code"]}).status_code == 410


def test_other_browser_cannot_hijack_pending_signup(client, outbox):
    client.post("/api/auth/signup", json={"name": "Victim", "email": "v@mail.aub.edu", "password": "victim-pw"})
    victim_code = outbox[-1]["code"]
    attacker = create_app().test_client()
    # Same email within the cooldown is refused, and a stranger has no pending sign-up to verify.
    assert attacker.post("/api/auth/signup", json={"name": "X", "email": "v@mail.aub.edu",
                                                    "password": "attacker"}).status_code == 429
    assert attacker.post("/api/auth/verify", json={"code": victim_code}).status_code == 404
    assert client.post("/api/auth/verify", json={"code": victim_code}).get_json()["user"]["name"] == "Victim"


def test_cancel_signup(client, outbox):
    client.post("/api/auth/signup", json={"name": "A", "email": "a@mail.aub.edu", "password": "longenough"})
    assert client.post("/api/auth/cancel-signup").get_json()["pendingEmail"] is None
    assert client.post("/api/auth/verify", json={"code": outbox[-1]["code"]}).status_code == 404
    # The address is free again straight away.
    assert sign_up(client, outbox).status_code == 200


def test_mail_failure_leaves_nothing_behind(client, monkeypatch):
    def boom(*args):
        raise mailer.MailError("smtp down")
    monkeypatch.setattr(mailer, "send_verification_code", boom)
    r = client.post("/api/auth/signup", json={"name": "A", "email": "a@mail.aub.edu", "password": "longenough"})
    assert r.status_code == 502 and client.get("/api/auth/me").get_json()["pendingEmail"] is None


def test_guest_theme_and_continue_as_guest(client, outbox):
    assert client.post("/api/auth/theme", json={"theme": "light"}).get_json()["theme"] == "light"
    assert client.post("/api/auth/theme", json={"theme": "pink"}).status_code == 400
    sign_up(client, outbox)
    g = client.post("/api/auth/guest").get_json()
    assert g["guest"] and g["user"] is None


@pytest.mark.parametrize("body", [
    {}, {"mode": "exam", "cipherId": "caesar", "correct": 1, "total": 1, "timeMs": 1},
    {"mode": "practice", "cipherId": "", "correct": 1, "total": 1, "timeMs": 1},
    {"mode": "practice", "cipherId": "caesar", "correct": 2, "total": 1, "timeMs": 1},
    {"mode": "practice", "cipherId": "caesar", "correct": True, "total": 1, "timeMs": 1},
    {"mode": "practice", "cipherId": "caesar", "correct": -1, "total": 1, "timeMs": 1},
])
def test_attempt_validation(client, body):
    r = client.post("/api/attempts", json=body)
    assert r.status_code == 400 and r.get_json()["ok"] is False


@pytest.mark.parametrize("email", ["lina@gmail.com", "lina@aub.edu", "lina@mail.aub.edu.evil.com", "lina@notmail.aub.edu"])
def test_signup_requires_aub_email(client, outbox, email):
    r = client.post("/api/auth/signup", json={"name": "Lina", "email": email, "password": "longenough"})
    body = r.get_json()
    assert r.status_code == 400 and body["ok"] is False and "@mail.aub.edu" in body["error"]
    assert outbox == []  # no code is emailed to a non-AUB address


def test_signup_accepts_aub_email_any_case(client, outbox):
    r = sign_up(client, outbox, email="Lina.Haddad@MAIL.AUB.EDU")
    assert r.get_json()["user"]["email"] == "lina.haddad@mail.aub.edu"


def test_mail_settings_file_and_env_override(tmp_path, monkeypatch):
    from app import _mail_settings
    f = tmp_path / "mail.env"
    f.write_text('# comment\nCIPHERLAB_SMTP_HOST=smtp.gmail.com\nCIPHERLAB_SMTP_USER="team@gmail.com"\n'
                 "CIPHERLAB_SMTP_PASSWORD=abcd efgh ijkl mnop\nUNRELATED=x\n", encoding="utf-8")
    monkeypatch.setenv("CIPHERLAB_MAIL_FILE", str(f))
    s = _mail_settings(str(tmp_path))
    assert s["CIPHERLAB_SMTP_HOST"] == "smtp.gmail.com" and s["CIPHERLAB_SMTP_USER"] == "team@gmail.com"
    assert s["CIPHERLAB_SMTP_PASSWORD"] == "abcd efgh ijkl mnop" and "UNRELATED" not in s
    monkeypatch.setenv("CIPHERLAB_SMTP_USER", "other@gmail.com")  # an exported value wins
    assert _mail_settings(str(tmp_path))["CIPHERLAB_SMTP_USER"] == "other@gmail.com"


def test_mail_settings_missing_file_means_email_off(tmp_path, monkeypatch):
    from app import _mail_settings
    monkeypatch.setenv("CIPHERLAB_MAIL_FILE", str(tmp_path / "missing.env"))
    assert _mail_settings(str(tmp_path))["CIPHERLAB_SMTP_HOST"] == ""


def test_gmail_without_password_keeps_email_off(tmp_path, monkeypatch):
    from app import _mail_settings
    f = tmp_path / "mail.env"
    f.write_text("CIPHERLAB_SMTP_HOST=smtp.gmail.com\nCIPHERLAB_SMTP_PORT=587\nCIPHERLAB_SMTP_USER=\n"
                 "CIPHERLAB_SMTP_PASSWORD=\n", encoding="utf-8")
    monkeypatch.setenv("CIPHERLAB_MAIL_FILE", str(f))
    assert _mail_settings(str(tmp_path))["CIPHERLAB_SMTP_HOST"] == ""
