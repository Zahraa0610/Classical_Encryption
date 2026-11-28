"""Run with:  cd backend && flask --app app run --debug   (serves on port 5000)"""
import os
import secrets
from datetime import timedelta

from flask import Flask

from core.api import api
from core.auth import auth
from core.registry import load_blueprints


def _secret_key(instance_path: str) -> str:
    """CIPHERLAB_SECRET if set, else a random key kept in instance/secret_key so logins
    survive a server restart. The instance folder is git-ignored."""
    if os.environ.get("CIPHERLAB_SECRET"):
        return os.environ["CIPHERLAB_SECRET"]
    path = os.path.join(instance_path, "secret_key")
    try:
        with open(path, encoding="utf-8") as f:
            key = f.read().strip()
            if key:
                return key
    except FileNotFoundError:
        pass
    key = secrets.token_hex(32)
    with open(path, "w", encoding="utf-8") as f:
        f.write(key)
    return key


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    os.makedirs(app.instance_path, exist_ok=True)
    app.config.update(
        SECRET_KEY=_secret_key(app.instance_path),
        CIPHERLAB_DB=os.environ.get("CIPHERLAB_DB") or os.path.join(app.instance_path, "cipherlab.sqlite3"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(days=30),
        # Email for sign-up verification codes (see core/mailer.py). Empty host = print to console.
        **{k: os.environ.get(k, "") for k in (
            "CIPHERLAB_SMTP_HOST", "CIPHERLAB_SMTP_PORT", "CIPHERLAB_SMTP_USER",
            "CIPHERLAB_SMTP_PASSWORD", "CIPHERLAB_SMTP_FROM")},
    )
    app.config.update(config or {})
    app.register_blueprint(api)
    app.register_blueprint(auth)
    for bp in load_blueprints():
        app.register_blueprint(bp)
    return app


app = create_app()
