"""Optional SMTP delivery for password-reset messages."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger(__name__)


def send_password_reset(to_email: str, reset_url: str, display_name: str) -> bool:
    """Send the reset email. Returns False when SMTP is not configured/fails.

    The API never reports delivery failure to the client (to avoid account
    enumeration); the server log is the operational evidence.
    """
    if not settings.smtp_configured:
        logger.warning(
            "SMTP is not configured; password reset for %s was generated but not emailed. Link: %s",
            to_email,
            reset_url,
        )
        return False

    message = EmailMessage()
    message["Subject"] = "Восстановление доступа — Фокус"
    message["From"] = settings.smtp_from
    message["To"] = to_email
    message.set_content(
        f"Здравствуйте, {display_name}!\n\n"
        "Вы запросили восстановление пароля в сервисе «Фокус».\n"
        f"Ссылка действует 60 минут:\n\n{reset_url}\n\n"
        "Если вы не запрашивали восстановление, просто проигнорируйте письмо.\n"
    )

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_username and settings.smtp_password:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
        logger.info("Password reset email sent to %s", to_email)
        return True
    except (OSError, smtplib.SMTPException):
        logger.exception("Failed to send password reset email to %s", to_email)
        return False
