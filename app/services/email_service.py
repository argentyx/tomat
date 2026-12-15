"""Optional SMTP delivery for password-reset codes."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger(__name__)

BANNER = "=" * 64


def log_reset_code(to_email: str, code: str, ttl_minutes: int, reason: str) -> None:
    """Печатает код в консоль сервера, пока почта не подключена.

    Найти его можно так: docker compose logs -f backend
    """
    logger.warning(
        "\n%s\n"
        "  КОД ВОССТАНОВЛЕНИЯ ПАРОЛЯ (вместо письма)\n"
        "  email: %s\n"
        "  код:   %s      (действует %s мин)\n"
        "  причина: %s\n"
        "%s",
        BANNER,
        to_email,
        code,
        ttl_minutes,
        reason,
        BANNER,
    )


def send_password_reset_code(
    to_email: str, code: str, display_name: str, ttl_minutes: int
) -> bool:
    """Send the reset code by email. Returns False when SMTP is unavailable.

    The API never reports delivery failure to the client (that would leak
    which addresses exist); the server log is the operational evidence.
    """
    if not settings.smtp_configured:
        log_reset_code(to_email, code, ttl_minutes, "SMTP не настроен")
        return False

    message = EmailMessage()
    message["Subject"] = "Код восстановления доступа — Фокус"
    message["From"] = settings.smtp_from
    message["To"] = to_email
    message.set_content(
        f"Здравствуйте, {display_name}!\n\n"
        "Вы запросили восстановление пароля в сервисе «Фокус».\n"
        f"Код подтверждения (действует {ttl_minutes} мин): {code}\n\n"
        "Введите его на странице восстановления и задайте новый пароль.\n"
        "Если вы не запрашивали восстановление, просто проигнорируйте письмо.\n"
    )

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_username and settings.smtp_password:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
        logger.info("Password reset code sent to %s", to_email)
        return True
    except (OSError, smtplib.SMTPException):
        logger.exception("Failed to send password reset code to %s", to_email)
        log_reset_code(to_email, code, ttl_minutes, "не удалось отправить письмо")
        return False
