"""Focus session endpoints (server-authoritative timer)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import (
    ActiveSessionResponse,
    SessionCompleteResponse,
    SessionOut,
    SessionStart,
)
from app.services import session_service
from app.ws import manager

router = APIRouter(prefix="/api/sessions", tags=["Фокус-сессии"])


async def _changed(user_id: int) -> None:
    await manager.broadcast(user_id, "session_changed")


@router.get("/active", response_model=ActiveSessionResponse)
def active_session(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ActiveSessionResponse:
    return session_service.get_active(db, current_user.id)


@router.get("", response_model=list[SessionOut])
def list_sessions(
    limit: int = Query(20, ge=1, le=100),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[SessionOut]:
    rows = session_service.list_sessions(db, current_user.id, limit, days)
    return [session_service.serialize(row) for row in rows]


@router.post("/start", response_model=SessionOut, status_code=201)
async def start_session(
    payload: SessionStart,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionOut:
    session = session_service.start_session(db, current_user, payload)
    await _changed(current_user.id)
    return session_service.serialize(session)


@router.post("/{session_id}/pause", response_model=SessionOut)
async def pause_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionOut:
    session = session_service.pause_session(db, current_user.id, session_id)
    await _changed(current_user.id)
    return session_service.serialize(session)


@router.post("/{session_id}/resume", response_model=SessionOut)
async def resume_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionOut:
    session = session_service.resume_session(db, current_user.id, session_id)
    await _changed(current_user.id)
    return session_service.serialize(session)


@router.post("/{session_id}/complete", response_model=SessionCompleteResponse)
async def complete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionCompleteResponse:
    response = session_service.complete_session(db, current_user.id, session_id)
    await _changed(current_user.id)
    return response


@router.post("/{session_id}/cancel", response_model=SessionOut)
async def cancel_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SessionOut:
    session = session_service.cancel_session(db, current_user.id, session_id)
    await _changed(current_user.id)
    return session_service.serialize(session)
