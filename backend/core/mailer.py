"""Sends the sign-up verification code.
Real email is sent over SMTP when CIPHERLAB_SMTP_HOST is set. Put the settings in
backend/instance/mail.env (git-ignored, never committed) or set them as environment
variables, for example a Gmail account with an App Password:

    CIPHERLAB_SMTP_HOST=smtp.gmail.com
    CIPHERLAB_SMTP_PORT=587            # 587 = STARTTLS, 465 = SSL
    CIPHERLAB_SMTP_USER=you@gmail.com
    CIPHERLAB_SMTP_PASSWORD=<16-character app password>
    CIPHERLAB_SMTP_FROM=CipherLab <you@gmail.com>   # optional, defaults to the user

Without CIPHERLAB_SMTP_HOST the code is printed in the Flask terminal instead, so
the app still works offline during development.
"""
import smtplib
import ssl
from email.message import EmailMessage

from flask import current_app


class MailError(Exception):
    """The email could not be sent."""


def _config(name: str, default: str = "") -> str:
    return str(current_app.config.get(name) or default)


def send_verification_code(to_email: str, name: str, code: str, minutes_valid: int) -> None:
    host = _config("CIPHERLAB_SMTP_HOST")
    if not host:
        print(f"\n[CipherLab] Verification code for {to_email}: {code} "
              f"(valid {minutes_valid} min; set CIPHERLAB_SMTP_HOST to send real email)\n", flush=True)
        return

    user = _config("CIPHERLAB_SMTP_USER")
    msg = EmailMessage()
    msg["Subject"] = f"Your CipherLab verification code: {code}"
    msg["From"] = _config("CIPHERLAB_SMTP_FROM", user)
    msg["To"] = to_email
    msg.set_content(
        f"Hi {name},\n\n"
        f"Your CipherLab verification code is: {code}\n\n"
        f"It expires in {minutes_valid} minutes. If you did not try to create a CipherLab "
        f"account, you can ignore this email.\n")

    try:
        port = int(_config("CIPHERLAB_SMTP_PORT", "587"))
        context = ssl.create_default_context()
        if port == 465:
            server = smtplib.SMTP_SSL(host, port, context=context, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
        with server:
            if port != 465:
                server.starttls(context=context)
            if user:
                # Google shows app passwords as "abcd efgh ijkl mnop"; the spaces are not part of it.
                password = _config("CIPHERLAB_SMTP_PASSWORD")
                if "gmail" in host.lower():
                    password = password.replace(" ", "")
                server.login(user, password)
            server.send_message(msg)
    except (OSError, smtplib.SMTPException, ValueError) as exc:
        current_app.logger.error("Could not send verification email to %s: %s", to_email, exc)
        raise MailError(str(exc)) from exc
