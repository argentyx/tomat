"""FastAPI application entrypoint."""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.database import SessionLocal
from app.models import User
from app.routers import account, auth, health, sessions, stats, tasks
from app.security import TokenError, decode_access_token
from app.ws import manager

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("focus")

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info(
        "Starting %s (env=%s, timezone=%s)",
        settings.app_name,
        settings.environment,
        settings.app_timezone,
    )
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            tables = db.execute(
                text(
                    "SELECT count(*) FROM information_schema.tables "
                    "WHERE table_schema='public' AND table_name IN "
                    "('users','tasks','focus_sessions','password_reset_tokens')"
                )
            ).scalar_one()
        if tables < 4:
            logger.warning(
                "Database schema is incomplete (%s/4 tables). Run `alembic upgrade head`.",
                tables,
            )
        else:
            logger.info("PostgreSQL connection OK")
    except SQLAlchemyError:
        logger.exception(
            "PostgreSQL is unreachable at startup. Check DATABASE_URL; /api/health will report degraded."
        )
    yield
    logger.info("Shutting down")


app = FastAPI(
    title="Фокус API",
    description=(
        "Задачи, помодоро-сессии и статистика. Все данные хранятся в PostgreSQL; "
        "доступ к ним — только через авторизованный API."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error [%s] %s %s", request_id, request.method, request.url.path)
        raise
    elapsed_ms = (time.perf_counter() - started) * 1000
    response.headers["X-Request-ID"] = request_id
    if not request.url.path.startswith("/assets"):
        logger.info(
            "%s %s -> %s (%.1f ms) [%s]",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
            request_id,
        )
    return response


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    errors = exc.errors()
    field_labels = {
        "email": "Email",
        "password": "Пароль",
        "new_password": "Новый пароль",
        "current_password": "Текущий пароль",
        "display_name": "Имя",
        "title": "Название",
        "due_date": "Дедлайн",
        "task_id": "Задача",
        "mode": "Режим",
        "planned_seconds": "Длительность",
        "token": "Токен",
    }
    safe_errors = [
        {
            "loc": [str(part) for part in error.get("loc", [])],
            "msg": str(error.get("msg", "")),
            "type": str(error.get("type", "")),
        }
        for error in errors
    ]
    if not errors:
        detail = "Проверьте введённые данные."
    else:
        first = errors[0]
        location = [
            str(part)
            for part in first.get("loc", [])
            if part not in ("body", "query", "path")
        ]
        field = location[-1] if location else None
        label = field_labels.get(field or "", field)
        message = str(first.get("msg", "Некорректное значение"))
        if first.get("type") == "missing":
            message = "заполните обязательное поле"
        elif first.get("type") in ("string_too_short", "too_short"):
            message = "слишком короткое значение"
        elif first.get("type") in ("string_too_long", "too_long"):
            message = "слишком длинное значение"
        elif first.get("type") == "value_error":
            message = message.removeprefix("Value error, ")
        detail = f"{label}: {message}" if label else message
    return JSONResponse(
        status_code=422, content={"detail": detail, "errors": safe_errors}
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_: Request, exc: StarletteHTTPException):
    detail = exc.detail
    if isinstance(detail, dict):
        content = detail
    else:
        content = {"detail": str(detail)}
    return JSONResponse(
        status_code=exc.status_code, content=content, headers=getattr(exc, "headers", None)
    )


app.include_router(auth.router)
app.include_router(account.router)
app.include_router(auth.legacy)
app.include_router(tasks.router)
app.include_router(sessions.router)
app.include_router(stats.router)
app.include_router(health.router)


def _allowed_ws_origins() -> set[str]:
    origins = set(settings.cors_origin_list)
    origins.add(settings.frontend_base_url.rstrip("/"))
    origins.update(
        {
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        }
    )
    return origins


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    origin = websocket.headers.get("origin")
    if origin and origin.rstrip("/") not in _allowed_ws_origins():
        await websocket.close(code=1008)
        return

    await websocket.accept()
    user_id: int | None = None
    try:
        raw = await asyncio.wait_for(websocket.receive_text(), timeout=10)
        token = raw
        if raw.startswith("{"):
            try:
                token = json.loads(raw).get("token", "")
            except json.JSONDecodeError:
                token = ""
        if not token:
            await websocket.close(code=1008)
            return

        payload = decode_access_token(token)
        user_id = int(payload["sub"])
        with SessionLocal() as db:
            user = db.get(User, user_id)
            if (
                user is None
                or not user.is_active
                or int(payload.get("ver", 0)) != int(user.token_version)
            ):
                await websocket.close(code=1008)
                return
    except (TimeoutError, TokenError, KeyError, TypeError, ValueError, WebSocketDisconnect):
        await websocket.close(code=1008)
        return

    await manager.connect(user_id, websocket)
    try:
        await websocket.send_text(
            json.dumps(
                {"type": "ready", "server_now": datetime.now(timezone.utc).isoformat()}
            )
        )
        while True:
            message = await websocket.receive_text()
            if message == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(user_id, websocket)


# Serve the built SPA from FastAPI when `frontend/dist` exists (single-origin deploy).
if (FRONTEND_DIST / "index.html").exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        if full_path.startswith(("api", "ws", "docs", "redoc", "openapi.json")):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        candidate = (FRONTEND_DIST / full_path).resolve()
        if (
            full_path
            and candidate.is_file()
            and FRONTEND_DIST.resolve() in candidate.parents
        ):
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
