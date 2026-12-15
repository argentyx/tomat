"""Registration, login and password-recovery endpoints."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import client_ip, get_current_user
from app.models import User
from app.schemas import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LegacyUserCreate,
    MessageResponse,
    ResetPasswordRequest,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserOut,
)
from app.security import limiter
from app.services import auth_service, email_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["Аккаунт"])
legacy = APIRouter(prefix="/api", tags=["Совместимость API"])


def _too_many(retry_after: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail="Слишком много попыток. Попробуйте чуть позже.",
        headers={"Retry-After": str(retry_after)},
    )


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: UserCreate, db: Session = Depends(get_db)) -> TokenResponse:
    user = auth_service.create_user(db, payload)
    return auth_service.token_response(user)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: UserLogin,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    key = f"login:{client_ip(request)}:{payload.email.lower()}"
    retry_after = limiter.check(key)
    if retry_after:
        raise _too_many(retry_after)
    user = auth_service.authenticate(db, payload.email, payload.password)
    limiter.reset(key)
    return auth_service.token_response(user)


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ForgotPasswordResponse:
    key = f"reset:{client_ip(request)}:{str(payload.email).lower()}"
    retry_after = limiter.check(key)
    if retry_after:
        raise _too_many(retry_after)

    code, user = auth_service.request_password_reset(
        db,
        str(payload.email),
        client_ip(request),
        request.headers.get("user-agent"),
    )
    if code and user is not None:
        # Код уходит письмом; пока SMTP не настроен — печатается в консоль.
        await asyncio.to_thread(
            email_service.send_password_reset_code,
            user.email,
            code,
            user.display_name,
            settings.reset_code_ttl_minutes,
        )

    return ForgotPasswordResponse(
        message="Если аккаунт с таким email существует, мы отправили код.",
        expires_in_minutes=settings.reset_code_ttl_minutes,
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest, request: Request, db: Session = Depends(get_db)
) -> MessageResponse:
    # Код короткий, поэтому ограничиваем перебор ещё и по IP + email.
    key = f"reset-verify:{client_ip(request)}:{str(payload.email).lower()}"
    retry_after = limiter.check(key)
    if retry_after:
        raise _too_many(retry_after)
    auth_service.reset_password(db, payload.email, payload.code, payload.new_password)
    limiter.reset(key)
    return MessageResponse(message="Пароль обновлён. Войдите с новым паролем.")


# ---------------------------------------------------------------------------
# Backwards-compatible aliases for the pre-redesign client / API consumers.
# ---------------------------------------------------------------------------


@legacy.post("/register", status_code=201)
def legacy_register(payload: LegacyUserCreate, db: Session = Depends(get_db)) -> dict:
    user = auth_service.create_legacy_user(db, payload)
    return {"id": user.id, "username": user.legacy_username, "email": user.email}


@legacy.post("/login", response_model=TokenResponse)
def legacy_login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    key = f"login:{client_ip(request)}:{form_data.username.lower()}"
    retry_after = limiter.check(key)
    if retry_after:
        raise _too_many(retry_after)
    user = auth_service.authenticate(db, form_data.username, form_data.password)
    limiter.reset(key)
    return auth_service.token_response(user)


@legacy.get("/me", response_model=UserOut)
def legacy_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
