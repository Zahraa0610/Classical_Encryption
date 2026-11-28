import pytest

from app import create_app


@pytest.fixture
def client():
    return create_app().test_client()


def attempt(correct=2, total=3, cipher="caesar"):
    return {"mode": "practice", "cipherId": cipher, "correct": correct, "total": total, "timeMs": 1200}


def test_guest_can_save_and_only_sees_own_attempts(client):
    me = client.get("/api/auth/me").get_json()
    assert me["ok"] and me["guest"] and me["user"] is None
    r = client.post("/api/attempts", json=attempt()).get_json()
    assert r["ok"] and set(r["attempt"]) == {"id", "mode", "cipherId", "correct", "total", "timeMs"}
    assert [a["correct"] for a in client.get("/api/attempts").get_json()] == [2]
    other = create_app().test_client()  # a second browser = a different guest
    assert other.get("/api/attempts").get_json() == []


def test_signup_logout_login_keeps_attempts_and_theme(client):
    client.post("/api/attempts", json=attempt(1, 1))  # guest progress moves to the new account
    r = client.post("/api/auth/signup", json={"name": "Lina", "email": "Lina@Mail.AUB.edu", "password": "secret123"})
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


def test_password_is_hashed(client):
    from core import db
    app = create_app()
    c = app.test_client()
    c.post("/api/auth/signup", json={"name": "A", "email": "a@mail.aub.edu", "password": "plaintext-pw"})
    with app.app_context(), db.connect() as conn:
        stored = conn.execute("SELECT password_hash FROM users").fetchone()[0]
    assert "plaintext-pw" not in stored and stored.startswith(("scrypt:", "pbkdf2:"))


@pytest.mark.parametrize("body", [
    {"name": "", "email": "a@mail.aub.edu", "password": "longenough"},
    {"name": "A", "email": "not-an-email", "password": "longenough"},
    {"name": "A", "email": "a@mail.aub.edu", "password": "short"},
    {"name": "A", "email": "a@mail.aub.edu"},
])
def test_signup_validation(client, body):
    r = client.post("/api/auth/signup", json=body)
    assert r.status_code == 400 and r.get_json()["ok"] is False


def test_duplicate_email(client):
    body = {"name": "A", "email": "a@mail.aub.edu", "password": "longenough"}
    assert client.post("/api/auth/signup", json=body).status_code == 200
    assert create_app().test_client().post("/api/auth/signup", json=body).status_code == 409


def test_guest_theme_and_continue_as_guest(client):
    assert client.post("/api/auth/theme", json={"theme": "light"}).get_json()["theme"] == "light"
    assert client.post("/api/auth/theme", json={"theme": "pink"}).status_code == 400
    client.post("/api/auth/signup", json={"name": "A", "email": "a@mail.aub.edu", "password": "longenough"})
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
def test_signup_requires_aub_email(client, email):
    r = client.post("/api/auth/signup", json={"name": "Lina", "email": email, "password": "longenough"})
    body = r.get_json()
    assert r.status_code == 400 and body["ok"] is False and "@mail.aub.edu" in body["error"]
    assert client.get("/api/auth/me").get_json()["user"] is None  # no account, not logged in


def test_signup_with_aub_email_logs_in_right_away(client):
    r = client.post("/api/auth/signup", json={"name": "Lina", "email": "Lina.Haddad@MAIL.AUB.EDU", "password": "longenough"})
    body = r.get_json()
    assert r.status_code == 200 and body["user"]["email"] == "lina.haddad@mail.aub.edu"
    assert client.get("/api/auth/me").get_json()["user"]["email"] == "lina.haddad@mail.aub.edu"
