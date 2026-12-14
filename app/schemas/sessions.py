"""Focus-session contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import SessionMode, SessionStatus
from app.schemas.stats import StatsOut


class SessionStart(BaseModel):
    mode: SessionMode = SessionMode.FOCUS
    task_id: int | None = None
    planned_seconds: int | None = Field(default=None, ge=5, le=7200)


class SessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mode: SessionMode
    status: SessionStatus
    planned_seconds: int
    remaining_seconds: int
    started_at: datetime
    ends_at: datetime | None
    completed_at: datetime | None
    task_id: int | None
    task_title: str | None = None


class SessionCompleteResponse(BaseModel):
    session: SessionOut
    stats: StatsOut
    suggested_break: SessionMode | None = None
    suggestion_seconds: int | None = None


class ActiveSessionResponse(BaseModel):
    session: SessionOut | None = None
    recently_completed: SessionOut | None = None
    suggested_break: SessionMode | None = None
    suggestion_seconds: int | None = None
    server_now: datetime
