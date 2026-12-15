"""Server-authoritative Pomodoro sessions.

The server stores the end timestamp of a running session, so a countdown
survives reloads, tab closes and multiple devices. A partial unique index in
PostgreSQL guarantees one live session per user.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import FocusSession, SessionMode, SessionStatus, Task, User
from app.schemas import (
    ActiveSessionResponse,
    SessionCompleteResponse,
    SessionOut,
    SessionStart,
)
from app.services.stats_service import get_stats, today_focus_count

MINUTES_PER_MODE: dict[SessionMode, int] = {
    SessionMode.FOCUS: 1,
    SessionMode.SHORT_BREAK: 1,
    SessionMode.LONG_BREAK: 1,
}

DEFAULT_SECONDS: dict[SessionMode, int] = {
    mode: minutes * 60 for mode, minutes in MINUTES_PER_MODE.items()
}
COMPLETION_TOLERANCE_SECONDS = 2
ACTIVE_STATUSES = (SessionStatus.RUNNING, SessionStatus.PAUSED)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def seconds_for(mode: SessionMode) -> int:
    return DEFAULT_SECONDS[mode]


def serialize(session: FocusSession) -> SessionOut:
    return SessionOut(
        id=session.id,
        mode=session.mode,
        status=session.status,
        planned_seconds=session.planned_seconds,
        remaining_seconds=session.remaining_seconds,
        started_at=session.started_at,
        ends_at=session.ends_at,
        completed_at=session.completed_at,
        task_id=session.task_id,
        task_title=session.task.title if session.task else session.task_title_snapshot,
    )


def _lock_user(db: Session, user_id: int) -> None:
    # Serialises start/pause/resume/complete for one account.
    db.execute(select(User.id).where(User.id == user_id).with_for_update()).scalar_one()


def _active(db: Session, user_id: int) -> FocusSession | None:
    return db.scalar(
        select(FocusSession).where(
            FocusSession.user_id == user_id,
            FocusSession.status.in_(ACTIVE_STATUSES),
        )
    )


def _suggest_break(db: Session, user_id: int) -> tuple[SessionMode | None, int | None]:
    count = today_focus_count(db, user_id)
    if count <= 0:
        return None, None
    mode = (
        SessionMode.LONG_BREAK
        if count % 4 == 0
        else SessionMode.SHORT_BREAK
    )
    return mode, seconds_for(mode)


def reconcile_expired(db: Session, user_id: int) -> list[FocusSession]:
    """Finish running sessions whose server-side deadline has passed."""
    now = now_utc()
    expired = list(
        db.scalars(
            select(FocusSession).where(
                FocusSession.user_id == user_id,
                FocusSession.status == SessionStatus.RUNNING,
                FocusSession.ends_at.is_not(None),
                FocusSession.ends_at <= now,
            )
        ).all()
    )
    for session in expired:
        session.status = SessionStatus.COMPLETED
        session.remaining_seconds = 0
        session.completed_at = session.ends_at or now
        session.ends_at = None
    if expired:
        db.commit()
    return expired


def get_active(db: Session, user_id: int) -> ActiveSessionResponse:
    expired = reconcile_expired(db, user_id)
    active = _active(db, user_id)

    recently_completed: FocusSession | None = None
    for session in expired:
        if session.mode == SessionMode.FOCUS:
            recently_completed = session
    if active is None and recently_completed is not None:
        suggestion, seconds = _suggest_break(db, user_id)
    else:
        suggestion, seconds = None, None

    return ActiveSessionResponse(
        session=serialize(active) if active else None,
        recently_completed=serialize(recently_completed) if recently_completed else None,
        suggested_break=suggestion,
        suggestion_seconds=seconds,
        server_now=now_utc(),
    )


def start_session(db: Session, user: User, payload: SessionStart) -> FocusSession:
    _lock_user(db, user.id)
    reconcile_expired(db, user.id)

    if _active(db, user.id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="У вас уже есть активная сессия",
        )

    task: Task | None = None
    if payload.task_id is not None:
        task = db.scalar(
            select(Task).where(Task.id == payload.task_id, Task.user_id == user.id)
        )
        if task is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена"
            )
        if task.completed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нельзя начать фокус по выполненной задаче",
            )

    planned_seconds = payload.planned_seconds or seconds_for(payload.mode)
    now = now_utc()
    session = FocusSession(
        user_id=user.id,
        task_id=task.id if task else None,
        mode=payload.mode,
        status=SessionStatus.RUNNING,
        planned_seconds=planned_seconds,
        remaining_seconds=planned_seconds,
        task_title_snapshot=task.title if task else None,
        started_at=now,
        ends_at=now + timedelta(seconds=planned_seconds),
    )
    db.add(session)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="У вас уже есть активная сессия",
        ) from exc
    db.refresh(session)
    return session


def _get_live_session(db: Session, user_id: int, session_id: int) -> FocusSession:
    session = db.scalar(
        select(FocusSession)
        .where(FocusSession.id == session_id, FocusSession.user_id == user_id)
        .with_for_update()
    )
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Сессия не найдена"
        )
    return session


def pause_session(db: Session, user_id: int, session_id: int) -> FocusSession:
    _lock_user(db, user_id)
    session = _get_live_session(db, user_id, session_id)
    if session.status == SessionStatus.PAUSED:
        return session
    if session.status != SessionStatus.RUNNING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Сессия уже завершена"
        )
    now = now_utc()
    remaining = 0
    if session.ends_at is not None:
        remaining = max(0, int((session.ends_at - now).total_seconds()))
    if remaining <= 0:
        session.status = SessionStatus.COMPLETED
        session.remaining_seconds = 0
        session.completed_at = session.ends_at or now
        session.ends_at = None
        db.commit()
        db.refresh(session)
        return session

    session.remaining_seconds = remaining
    session.status = SessionStatus.PAUSED
    session.ends_at = None
    db.commit()
    db.refresh(session)
    return session


def resume_session(db: Session, user_id: int, session_id: int) -> FocusSession:
    _lock_user(db, user_id)
    session = _get_live_session(db, user_id, session_id)
    if session.status == SessionStatus.RUNNING:
        return session
    if session.status != SessionStatus.PAUSED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Сессия уже завершена"
        )
    if session.remaining_seconds <= 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Сессия уже завершена"
        )
    session.status = SessionStatus.RUNNING
    session.ends_at = now_utc() + timedelta(seconds=session.remaining_seconds)
    db.commit()
    db.refresh(session)
    return session


def complete_session(
    db: Session, user_id: int, session_id: int
) -> SessionCompleteResponse:
    _lock_user(db, user_id)
    session = _get_live_session(db, user_id, session_id)
    if session.status == SessionStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Сессия уже завершена"
        )
    if session.status != SessionStatus.RUNNING or session.ends_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Сначала снимите паузу или завершите сессию",
        )

    now = now_utc()
    if now < session.ends_at - timedelta(seconds=COMPLETION_TOLERANCE_SECONDS):
        left = max(0, int((session.ends_at - now).total_seconds()))
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Сессия ещё идёт: осталось {left} с",
        )

    session.status = SessionStatus.COMPLETED
    session.remaining_seconds = 0
    session.completed_at = session.ends_at if session.ends_at <= now else now
    session.ends_at = None
    db.commit()
    db.refresh(session)

    suggestion, suggestion_seconds = (
        _suggest_break(db, user_id) if session.mode == SessionMode.FOCUS else (None, None)
    )
    return SessionCompleteResponse(
        session=serialize(session),
        stats=get_stats(db, user_id),
        suggested_break=suggestion,
        suggestion_seconds=suggestion_seconds,
    )


def cancel_session(db: Session, user_id: int, session_id: int) -> FocusSession:
    _lock_user(db, user_id)
    session = _get_live_session(db, user_id, session_id)
    if session.status not in ACTIVE_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Сессия уже завершена"
        )
    now = now_utc()
    if session.status == SessionStatus.RUNNING and session.ends_at is not None:
        session.remaining_seconds = max(
            0, int((session.ends_at - now).total_seconds())
        )
    session.status = SessionStatus.CANCELLED
    session.ends_at = None
    session.completed_at = now
    db.commit()
    db.refresh(session)
    return session


def list_sessions(
    db: Session, user_id: int, limit: int = 20, days: int = 30
) -> list[FocusSession]:
    since = now_utc() - timedelta(days=days)
    return list(
        db.scalars(
            select(FocusSession)
            .where(
                FocusSession.user_id == user_id,
                FocusSession.started_at >= since,
                FocusSession.status.in_(
                    (SessionStatus.COMPLETED, SessionStatus.CANCELLED)
                ),
            )
            .order_by(FocusSession.started_at.desc())
            .limit(limit)
        ).all()
    )
