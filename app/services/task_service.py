"""Task CRUD, filters, search and sorting."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app.models import Task, User
from app.schemas import TaskCreate, TaskUpdate


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_tasks(
    db: Session,
    user_id: int,
    task_status: str = "all",
    query: str | None = None,
    sort: str = "created",
) -> list[Task]:
    statement = select(Task).where(Task.user_id == user_id)

    if task_status == "active":
        statement = statement.where(Task.completed.is_(False))
    elif task_status == "completed":
        statement = statement.where(Task.completed.is_(True))
    elif task_status != "all":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Неизвестный фильтр задач",
        )

    if query and query.strip():
        term = _escape_like(query.strip())
        statement = statement.where(Task.title.ilike(f"%{term}%", escape="\\"))

    if sort == "due":
        statement = statement.order_by(
            case((Task.due_date.is_(None), 1), else_=0),
            Task.due_date.asc(),
            Task.completed.asc(),
            Task.id.desc(),
        )
    elif sort == "title":
        statement = statement.order_by(Task.title.asc(), Task.id.asc())
    elif sort == "created":
        statement = statement.order_by(Task.completed.asc(), Task.created_at.desc(), Task.id.desc())
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Неизвестный способ сортировки",
        )

    return list(db.scalars(statement).all())


def get_task(db: Session, user_id: int, task_id: int) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user_id))
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена"
        )
    return task


def create_task(db: Session, user: User, payload: TaskCreate) -> Task:
    task = Task(
        user_id=user.id,
        title=payload.title,
        due_date=payload.due_date,
        completed=False,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def update_task(db: Session, user_id: int, task_id: int, payload: TaskUpdate) -> Task:
    task = get_task(db, user_id, task_id)
    fields = payload.model_fields_set

    if "title" in fields and payload.title is not None:
        task.title = payload.title
    if "due_date" in fields:
        task.due_date = payload.due_date
    if "completed" in fields and payload.completed is not None:
        was_completed = task.completed
        task.completed = payload.completed
        if payload.completed and not was_completed:
            task.completed_at = datetime.now(timezone.utc)
        elif not payload.completed:
            task.completed_at = None

    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, user_id: int, task_id: int) -> None:
    task = get_task(db, user_id, task_id)
    db.delete(task)
    db.commit()


def delete_completed(db: Session, user_id: int) -> int:
    completed = list(
        db.scalars(
            select(Task).where(Task.user_id == user_id, Task.completed.is_(True))
        ).all()
    )
    for task in completed:
        db.delete(task)
    db.commit()
    return len(completed)
