"""Password hashing, JWT issuing/decoding and rate limiting helpers."""

from __future__ import annotations

import secrets
import threading
import time
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Used to keep login timing similar when the account does not exist.
_DUMMY_HASH = pwd_context.hash(secrets.token_urlsafe(16))


class TokenError(Exception):
    pass


def hash_password(password: str) -> str:
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Пароль должен занимать не больше 72 байт")
    return pwd_context.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    if len(password.encode("utf-8")) > 72:
        return False
    try:
        return pwd_context.verify(password, hashed_password)
    except (ValueError, TypeError):
        return False


def verify_dummy_password(password: str) -> None:
    try:
        pwd_context.verify(password[:72], _DUMMY_HASH)
    except (ValueError, TypeError):
        pass


def create_access_token(user_id: int, token_version: int) -> str:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(user_id),
        "ver": token_version,
        "iat": int(now.timestamp()),
        "exp": expires,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except JWTError as exc:  # expired, malformed or wrong signature
        raise TokenError("Неверный или просроченный токен") from exc
    if not payload.get("sub"):
        raise TokenError("Неверный токен")
    return payload


class RateLimiter:
    """Small in-process sliding-window limiter for auth endpoints.

    Suitable for a single uvicorn worker; replace with Redis when scaling out.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, list[float]] = {}

    def _fresh(self, key: str, window: int) -> list[float]:
        cutoff = time.monotonic() - window
        hits = [stamp for stamp in self._hits.get(key, []) if stamp > cutoff]
        self._hits[key] = hits
        return hits

    def check(self, key: str) -> int:
        """Return retry-after seconds, or 0 when the request is allowed."""
        with self._lock:
            hits = self._fresh(key, settings.rate_limit_window_seconds)
            if len(hits) >= settings.rate_limit_attempts:
                retry_after = max(
                    1,
                    int(
                        settings.rate_limit_window_seconds
                        - (time.monotonic() - hits[0])
                    ),
                )
                return retry_after
            hits.append(time.monotonic())
            return 0

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()
