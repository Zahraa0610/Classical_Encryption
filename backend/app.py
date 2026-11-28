"""Run with:  cd backend && flask --app app run --debug   (serves on port 5000)"""
import os
import secrets
from datetime import timedelta

import click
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


SMTP_KEYS = ("CIPHERLAB_SMTP_HOST", "CIPHERLAB_SMTP_PORT", "CIPHERLAB_SMTP_USER",
             "CIPHERLAB_SMTP_PASSWORD", "CIPHERLAB_SMTP_FROM")


def _mail_settings(instance_path: str) -> dict:
    """Email settings from instance/mail.env (KEY=value lines, git-ignored), overridden by
    environment variables of the same name. CIPHERLAB_MAIL_FILE points elsewhere (tests)."""
    path = os.environ.get("CIPHERLAB_MAIL_FILE") or os.path.join(instance_path, "mail.env")
    settings = {k: "" for k in SMTP_KEYS}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = (part.strip() for part in line.split("=", 1))
                if key in settings:
                    settings[key] = value.strip("'\"")
    except FileNotFoundError:
        pass
    for key in SMTP_KEYS:
        if os.environ.get(key):
            settings[key] = os.environ[key]
    # Gmail needs both a login and an app password; until both are filled in, keep email off
    # (codes are printed in the terminal) instead of failing every sign up.
    if "gmail" in settings["CIPHERLAB_SMTP_HOST"].lower() and not (
            settings["CIPHERLAB_SMTP_USER"] and settings["CIPHERLAB_SMTP_PASSWORD"]):
        settings["CIPHERLAB_SMTP_HOST"] = ""
    return settings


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
        **_mail_settings(app.instance_path),
    )
    app.config.update(config or {})
    app.register_blueprint(api)
    app.register_blueprint(auth)
    for bp in load_blueprints():
        app.register_blueprint(bp)

    @app.cli.command("send-test-email")
    @click.argument("to")
    def send_test_email(to):
        """Send a sample verification code to TO, to check the email settings."""
        from core import mailer
        if not app.config["CIPHERLAB_SMTP_HOST"]:
            raise click.ClickException("Email is off: fill in backend/instance/mail.env first.")
        try:
            mailer.send_verification_code(to, "CipherLab tester", "123456", 15)
        except mailer.MailError as exc:
            raise click.ClickException(f"Sending failed: {exc}")
        click.echo(f"Sent a test email to {to}. Check the inbox and the Junk folder.")

    return app


app = create_app()
if app.config["CIPHERLAB_SMTP_HOST"]:
    print(f"[CipherLab] Email: verification codes are sent from {app.config['CIPHERLAB_SMTP_USER']}.", flush=True)
else:
    print("[CipherLab] Email: OFF. Verification codes are printed in this terminal. "
          "Fill in backend/instance/mail.env to send real emails.", flush=True)
