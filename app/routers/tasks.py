"""Task CRUD API with filtering, search, sorting and live updates."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import MessageResponse, TaskCreate, TaskOut, TaskUpdate
from app.services import task_service
from app.ws import manager

router = APIRouter(prefix="/api/tasks", tags=["Задачи"])


@router.get("", response_model=list[TaskOut])
def list_tasks(
    task_status: Literal["all", "active", "completed"] = Query("all", alias="status"),
    q: str | None = Query(default=None, max_length=100),
    sort: Literal["created", "due", "title"] = "created",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list:
    return task_service.list_tasks(db, current_user.id, task_status, q, sort)


@router.post("", response_model=TaskOut, status_code=201)
async def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = task_service.create_task(db, current_user, payload)
    await manager.broadcast(current_user.id, "tasks_changed")
    return task


@router.delete("/completed", response_model=MessageResponse)
async def delete_completed_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    deleted = task_service.delete_completed(db, current_user.id)
    await manager.broadcast(current_user.id, "tasks_changed")
    return MessageResponse(message=f"Удалено выполненных задач: {deleted}")


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return task_service.get_task(db, current_user.id, task_id)


@router.put("/{task_id}", response_model=TaskOut)
@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: int,
    payload: TaskUpdate | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload is None:
        # Legacy client omitted the body to toggle completion.
        task = task_service.get_task(db, current_user.id, task_id)
        payload = TaskUpdate(completed=not task.completed)
    task = task_service.update_task(db, current_user.id, task_id, payload)
    await manager.broadcast(current_user.id, "tasks_changed")
    return task


@router.delete("/{task_id}", response_model=MessageResponse)
async def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    task_service.delete_task(db, current_user.id, task_id)
    await manager.broadcast(current_user.id, "tasks_changed")
    return MessageResponse(message="Задача удалена")
