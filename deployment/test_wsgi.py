"""Run from repository root: python -m pytest deployment/test_wsgi.py -q."""
import re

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


def test_secure_login_cookie_and_account_survive_app_restart(client):
    origin = "https://cipherlab.test"
    credentials = {"name": "Deployment Test", "email": "deploy@example.test", "password": "test-password-123"}
    response = client.post("/api/auth/signup", json=credentials, base_url=origin)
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
