"""Pydantic contracts grouped by domain.

Domain modules import each other directly; this package re-exports the public
names so routers and services can keep using ``from app.schemas import ...``.
"""

from app.schemas.account import (
    AccountDeleteRequest,
    PasswordChange,
    ProfileUpdate,
)
from app.schemas.auth import (
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LegacyUserCreate,
    ResetPasswordRequest,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserOut,
)
from app.schemas.common import MessageResponse, validate_password
from app.schemas.sessions import (
    ActiveSessionResponse,
    SessionCompleteResponse,
    SessionOut,
    SessionStart,
)
from app.schemas.stats import StatsOut, TaskStat, TodayStats, WeekDay
from app.schemas.tasks import TaskCreate, TaskOut, TaskUpdate

__all__ = [
    "AccountDeleteRequest",
    "ActiveSessionResponse",
    "ForgotPasswordRequest",
    "ForgotPasswordResponse",
    "LegacyUserCreate",
    "MessageResponse",
    "PasswordChange",
    "ProfileUpdate",
    "ResetPasswordRequest",
    "SessionCompleteResponse",
    "SessionOut",
    "SessionStart",
    "StatsOut",
    "TaskCreate",
    "TaskOut",
    "TaskStat",
    "TaskUpdate",
    "TodayStats",
    "TokenResponse",
    "UserCreate",
    "UserLogin",
    "UserOut",
    "WeekDay",
    "validate_password",
]
