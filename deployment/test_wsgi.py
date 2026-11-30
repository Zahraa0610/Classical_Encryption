"""Run from repository root: python -m pytest deployment/test_wsgi.py -q."""
import json
from pathlib import Path
import re
import sqlite3

import pytest

from deployment.wsgi import ROOT, create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("CIPHERLAB_SECRET", "test-only-secret-" * 4)
    monkeypatch.setenv("CIPHERLAB_DB", str(tmp_path / "test.sqlite3"))
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


@pytest.mark.parametrize("path", ["/", "/cipher/hill", "/cipher/playfair", "/birthday", "/practice", "/dashboard", "/guide"])
def test_direct_pages_serve_react(client, path):
    response = client.get(path, base_url="https://cipherlab.test")
    assert response.status_code == 200
    assert response.mimetype == "text/html"
    assert response.data == (ROOT / "frontend/dist/index.html").read_bytes()
    assert response.cache_control.max_age == 0


def test_built_javascript_is_served_with_long_cache(client):
    html = client.get("/").get_data(as_text=True)
    script = re.search(r'src="(/assets/[^\"]+\.js)"', html).group(1)
    response = client.get(script)
    assert response.status_code == 200
    assert "javascript" in response.mimetype
    assert response.cache_control.max_age == 31536000


@pytest.mark.parametrize("path", ["/assets/missing.js", "/assets/missing", "/missing.css", "/../backend/app.py", "/%2e%2e/backend/requirements.txt"])
def test_missing_assets_and_traversal_are_not_spa_pages(client, path):
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("path", ["/api", "/api/missing", "/api/auth/missing"])
def test_unknown_api_remains_a_json_error(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert response.is_json
    assert response.json["ok"] is False


def test_health_and_all_six_cipher_apis(client):
    assert client.get("/healthz").json == {"ok": True, "service": "CipherLab"}
    response = client.get("/api/ciphers")
    assert response.status_code == 200
    assert {cipher["id"] for cipher in response.json} == {
        "caesar", "mono", "affine", "vigenere", "playfair", "hill"}


@pytest.mark.parametrize("key,plain,encrypted", [
    ([[3, 3], [2, 5]], "HELP", "HIAT"),
    ([[6, 24, 1], [13, 16, 10], [20, 17, 15]], "ACT", "POH"),
])
def test_hill_api_contract_survives_production_wrapper(client, key, plain, encrypted):
    for action, text, expected in [("encrypt", plain, encrypted), ("decrypt", encrypted, plain)]:
        response = client.post(f"/api/ciphers/hill/{action}", json={"key": key, "text": text})
        assert response.status_code == 200
        assert response.json["output"] == expected
        assert response.json["steps"]


def test_birthday_api_survives_production_wrapper(client):
    response = client.post("/api/labs/birthday/probability", json={"people": 23})
    assert response.status_code == 200
    assert response.is_json


def test_secure_login_cookie_and_account_survive_app_restart(client, monkeypatch):
    from core import mailer

    sent = []
    monkeypatch.setattr(mailer, "send_verification_code", lambda to, name, code, minutes: sent.append(code))
    origin = "https://cipherlab.test"
    credentials = {"name": "Deployment Test", "email": "deployment-test@mail.aub.edu", "password": "test-password-123"}
    pending = client.post("/api/auth/signup", json=credentials, base_url=origin)
    assert pending.status_code == 200 and pending.json["pending"]
    response = client.post("/api/auth/verify", json={"code": sent[-1]}, base_url=origin)
    assert response.status_code == 200
    cookie = response.headers["Set-Cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert client.get("/api/auth/me", base_url=origin).json["user"]["email"] == credentials["email"]
    # Recreate the server with the same secret and database, simulating a process restart.
    restarted = create_app().test_client()
    restarted.set_cookie("session", client.get_cookie("session", domain="cipherlab.test").value, domain="cipherlab.test")
    assert restarted.get("/api/auth/me", base_url=origin).json["user"]["email"] == credentials["email"]
    restarted.delete_cookie("session", domain="cipherlab.test")
    assert restarted.post("/api/auth/login", json=credentials, base_url=origin).json["ok"]


@pytest.mark.parametrize("secret", [None, "short"])
def test_missing_or_short_secret_stops_startup(monkeypatch, secret):
    if secret is None:
        monkeypatch.delenv("CIPHERLAB_SECRET", raising=False)
    else:
        monkeypatch.setenv("CIPHERLAB_SECRET", secret)
    with pytest.raises(RuntimeError, match="CIPHERLAB_SECRET"):
        create_app()


def test_missing_frontend_build_stops_startup(tmp_path, monkeypatch):
    monkeypatch.setenv("CIPHERLAB_SECRET", "test-only-secret-" * 4)
    with pytest.raises(RuntimeError, match="React build missing"):
        create_app(tmp_path)


@pytest.fixture
def read_only_source(monkeypatch):
    """Model the non-root Docker process: SQLite cannot write beside source code."""
    connect = sqlite3.connect

    def guarded_connect(path, *args, **kwargs):
        if Path(path).resolve().is_relative_to(ROOT / "backend"):
            raise sqlite3.OperationalError("unable to open database file")
        return connect(path, *args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", guarded_connect)


def test_duel_runs_with_read_only_source_and_survives_process_restart(client, monkeypatch, read_only_source):
    from labs.rooms import db as store

    now = [1_000_000]
    monkeypatch.setattr(store, "now_ms", lambda: now[0])
    first = client.post("/api/rooms/create", json={
        "mode": "duel", "name": "Player One", "ciphers": ["caesar"],
        "count": 1, "questionTimeS": 30})
    assert first.status_code == 200
    creator = first.json
    code = creator["code"]
    assert Path(client.application.config["ROOMS_DB"]).parent == Path(client.application.config["CIPHERLAB_DB"]).parent
    # A second browser joins the same production-configured application.
    opponent = client.application.test_client()
    second = opponent.post(f"/api/rooms/{code}/join", json={"name": "Player Two"})
    assert second.status_code == 200
    for device, player in [(client, creator), (opponent, second.json)]:
        assert device.post(f"/api/rooms/{code}/ready", json={"ready": True},
                           headers={"X-Room-Token": player["token"]}).status_code == 200
    headers = {"X-Room-Token": creator["token"]}
    assert client.get(f"/api/rooms/{code}/state", headers=headers).json["room"]["status"] == "countdown"
    now[0] += 3000
    state = client.get(f"/api/rooms/{code}/state", headers=headers)
    assert state.json["room"]["status"] == "running"
    assert state.json["question"]["cipherId"] == "caesar"
    # Retrieve the generated answer server-side; it is not exposed to players.
    with client.application.app_context(), store.transaction() as db:
        question = db.execute("SELECT data FROM questions WHERE idx = 0").fetchone()
        expected = json.loads(question["data"])["answer"]
    answered = client.post(f"/api/rooms/{code}/answer", json={"index": 0, "answer": expected}, headers=headers)
    assert answered.status_code == 200 and answered.json["won"]
    # The room lives in SQLite, not memory: another process can still read it.
    restarted = create_app().test_client()
    result = restarted.get(f"/api/rooms/{code}/state", headers=headers)
    assert result.status_code == 200
    assert result.json["room"]["status"] == "ended"
    assert result.json["duel"]["winnerId"] == creator["playerId"]
    assert restarted.post(f"/api/rooms/{code}/rematch", json={}, headers=headers).status_code == 200


def test_teacher_competition_uses_writable_database(client, read_only_source):
    teacher = client.post("/api/rooms/teacher", json={})
    assert teacher.status_code == 200
    headers = {"X-Room-Token": teacher.json["teacherToken"]}
    room = client.post("/api/rooms/create", json={
        "mode": "competition", "title": "Deployment check", "ciphers": ["caesar"],
        "count": 1, "timeLimitMin": 5}, headers=headers)
    assert room.status_code == 200
    assert client.get("/api/rooms/mine", headers=headers).json["rooms"][0]["code"] == room.json["code"]


def test_custom_rooms_database_creates_parent_directory(tmp_path, monkeypatch, read_only_source):
    monkeypatch.setenv("CIPHERLAB_SECRET", "test-only-secret-" * 4)
    monkeypatch.setenv("CIPHERLAB_DB", str(tmp_path / "accounts" / "accounts.sqlite3"))
    path = tmp_path / "different" / "nested" / "rooms.sqlite3"
    monkeypatch.setenv("CIPHERLAB_ROOMS_DB", str(path))
    app = create_app()
    response = app.test_client().post("/api/rooms/create", json={
        "mode": "duel", "name": "Player", "ciphers": ["caesar"], "count": 1, "questionTimeS": 30})
    assert response.status_code == 200
    assert path.is_file()
