"""User registration, authentication and password-reset business logic."""

from __future__ import annotations

import hashlib
import hmac
import logging
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models import PasswordResetToken, User
from app.schemas import TokenResponse, UserCreate, UserOut
from app.security import (
    create_access_token,
    hash_password,
    verify_dummy_password,
    verify_password,
)

logger = logging.getLogger(__name__)

RESET_CODE_LENGTH = 6


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _code_hash(user_id: int, code: str) -> str:
    """HMAC от кода вместо простого SHA-256.

    Код состоит из 6 цифр, поэтому при утечке БД его легко перебрать по
    хешу. Ключом служит SECRET_KEY, который в БД не лежит.
    """
    return hmac.new(
        settings.secret_key.encode("utf-8"),
        f"{user_id}:{code}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def generate_reset_code() -> str:
    return f"{secrets.randbelow(10 ** RESET_CODE_LENGTH):0{RESET_CODE_LENGTH}d}"


def _invalid_code() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Код неверный или истёк. Запросите новый код.",
    )


def create_user(db: Session, payload: UserCreate) -> User:
    email = normalize_email(str(payload.email))
    existing = db.scalar(select(User).where(func.lower(User.email) == email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Аккаунт с таким email уже существует",
        )
    user = User(
        email=email,
        display_name=payload.display_name,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Аккаунт с таким email уже существует",
        ) from exc
    db.refresh(user)
    logger.info("Registered user id=%s", user.id)
    return user


def find_by_identifier(db: Session, identifier: str) -> User | None:
    raw = identifier.strip()
    lowered = raw.lower()
    return db.scalar(
        select(User).where(
            or_(
                func.lower(User.email) == lowered,
                func.lower(User.legacy_username) == lowered,
            )
        )
    )


def create_legacy_user(db: Session, payload) -> User:
    """Create an account from the old username/password client payload."""
    username = payload.username
    existing = db.scalar(
        select(User).where(func.lower(User.legacy_username) == username.lower())
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким именем уже существует",
        )
    slug = re.sub(r"[^a-z0-9._-]+", "-", username.lower()).strip("-") or "user"
    email = f"{slug}@legacy.example.com"
    counter = 1
    while db.scalar(select(User).where(func.lower(User.email) == email)):
        counter += 1
        email = f"{slug}-{counter}@legacy.example.com"

    user = User(
        email=email,
        display_name=username,
        legacy_username=username,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Пользователь с таким именем уже существует",
        ) from exc
    db.refresh(user)
    return user


def authenticate(db: Session, identifier: str, password: str) -> User:
    user = find_by_identifier(db, identifier)
    if user is None:
        verify_dummy_password(password)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Аккаунт отключён",
        )
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return user


def issue_token(user: User) -> str:
    return create_access_token(user.id, user.token_version)


def token_response(user: User) -> TokenResponse:
    """Build the standard auth response shared by auth and account routers."""
    return TokenResponse(
        access_token=issue_token(user),
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


def request_password_reset(
    db: Session, email: str, requested_ip: str | None, user_agent: str | None
) -> tuple[str | None, User | None]:
    """Create a reset code. Returns (raw code, user) or (None, None).

    The code is what the user receives by email; it is only stored as an
    HMAC so a database dump does not reveal pending codes.
    """
    user = db.scalar(select(User).where(func.lower(User.email) == normalize_email(email)))
    if user is None:
        # Same response shape/timing for unknown addresses.
        return None, None

    now = datetime.now(timezone.utc)
    previous = db.scalars(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
    ).all()
    for token in previous:
        token.used_at = now

    # Демо: RESET_CODE_STATIC задаёт постоянный код; иначе — случайный.
    code = settings.reset_code_static or generate_reset_code()
    record = PasswordResetToken(
        user_id=user.id,
        token_hash=_code_hash(user.id, code),
        expires_at=now + timedelta(minutes=settings.reset_code_ttl_minutes),
        attempts=0,
        requested_ip=requested_ip,
        user_agent=(user_agent or "")[:500] or None,
    )
    db.add(record)
    db.commit()
    logger.info("Password reset code issued for user id=%s", user.id)
    return code, user


def reset_password(db: Session, email: str, code: str, new_password: str) -> User:
    now = datetime.now(timezone.utc)
    user = db.scalar(select(User).where(func.lower(User.email) == normalize_email(email)))
    if user is None or not user.is_active:
        raise _invalid_code()

    record = db.scalar(
        select(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .order_by(PasswordResetToken.created_at.desc())
        .limit(1)
        .with_for_update()
    )
    if record is None or record.expires_at <= now:
        raise _invalid_code()

    if record.attempts >= settings.reset_code_max_attempts:
        record.used_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Слишком много неверных попыток. Запросите новый код.",
        )

    if not hmac.compare_digest(record.token_hash, _code_hash(user.id, code)):
        record.attempts += 1
        db.commit()
        raise _invalid_code()

    user.hashed_password = hash_password(new_password)
    user.token_version += 1
    record.used_at = now
    db.commit()
    db.refresh(user)
    logger.info("Password reset completed for user id=%s", user.id)
    return user
