"""Shared pytest setup: every test uses its own throwaway accounts/attempts database,
and verification emails are captured in memory instead of being sent."""
import pytest

SMTP_VARS = ("CIPHERLAB_SMTP_HOST", "CIPHERLAB_SMTP_PORT", "CIPHERLAB_SMTP_USER",
             "CIPHERLAB_SMTP_PASSWORD", "CIPHERLAB_SMTP_FROM")


@pytest.fixture(autouse=True)
def _cipherlab_db(tmp_path, monkeypatch):
    monkeypatch.setenv("CIPHERLAB_DB", str(tmp_path / "cipherlab.sqlite3"))
    monkeypatch.setenv("CIPHERLAB_MAIL_FILE", str(tmp_path / "no-mail.env"))  # ignore the real mail.env
    for var in SMTP_VARS:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    """List of {"to", "name", "code"} for every verification email the app 'sent'."""
    from core import mailer
    sent = []
    monkeypatch.setattr(mailer, "send_verification_code",
                        lambda to, name, code, minutes: sent.append({"to": to, "name": name, "code": code}))
    return sent
