"""Shared validation helpers and generic response models."""

from __future__ import annotations

from pydantic import BaseModel


def validate_password(value: str) -> str:
    """Shared password policy for registration, reset and password change."""
    if len(value) < 8:
        raise ValueError("Пароль должен содержать минимум 8 символов")
    if len(value.encode("utf-8")) > 72:
        raise ValueError("Пароль должен занимать не больше 72 байт")
    if not value.strip():
        raise ValueError("Пароль не может состоять только из пробелов")
    return value


class MessageResponse(BaseModel):
    message: str
