"""Safely import legacy SQLite accounts/tasks into PostgreSQL.

Usage:
    python -m scripts.import_legacy --sqlite "focus 2.db" --dry-run
    python -m scripts.import_legacy --sqlite "focus 2.db"

Password hashes are copied unchanged, so legacy users keep their old passwords
and can sign in with their username (the email is a non-routable placeholder).
The script is idempotent: users already present by legacy username/email are
skipped together with their tasks.
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Task, User


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9._-]+", "-", value.lower()).strip("-")
    return slug or "legacy"


def unique_email(db: Session, username: str) -> str:
    base = f"{slugify(username)}@legacy.example.com"
    candidate = base
    counter = 1
    while db.scalar(select(User.id).where(User.email == candidate)) is not None:
        counter += 1
        candidate = f"{slugify(username)}-{counter}@legacy.example.com"
    return candidate


def read_sqlite(path: Path) -> tuple[list[dict], list[dict]]:
    if not path.exists():
        raise FileNotFoundError(path)
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        users = (
            [dict(row) for row in connection.execute("SELECT * FROM users")]
            if "users" in tables
            else []
        )
        tasks = (
            [dict(row) for row in connection.execute("SELECT * FROM tasks")]
            if "tasks" in tables
            else []
        )
        return users, tasks
    finally:
        connection.close()


def import_file(db: Session, path: Path, dry_run: bool) -> dict:
    users, tasks = read_sqlite(path)
    report = {
        "file": str(path),
        "users_total": len(users),
        "users_imported": 0,
        "users_skipped": 0,
        "tasks_imported": 0,
        "tasks_skipped": 0,
    }

    for row in users:
        username = str(row.get("username") or "").strip()
        hashed = row.get("hashed_password")
        if not username or not hashed:
            report["users_skipped"] += 1
            continue
        existing = db.scalar(
            select(User).where(
                or_(
                    User.legacy_username == username,
                    User.email == f"{slugify(username)}@legacy.example.com",
                )
            )
        )
        if existing is not None:
            report["users_skipped"] += 1
            report["tasks_skipped"] += sum(
                1 for task in tasks if task.get("user_id") == row.get("id")
            )
            continue

        user = User(
            email=unique_email(db, username),
            display_name=username,
            legacy_username=username,
            hashed_password=str(hashed),
            is_active=True,
        )
        db.add(user)
        db.flush()
        report["users_imported"] += 1

        now = datetime.now(timezone.utc)
        for task in tasks:
            if task.get("user_id") != row.get("id"):
                continue
            title = str(task.get("title") or "").strip()
            if not title:
                report["tasks_skipped"] += 1
                continue
            completed = bool(task.get("completed"))
            db.add(
                Task(
                    user_id=user.id,
                    title=title[:255],
                    completed=completed,
                    completed_at=now if completed else None,
                )
            )
            report["tasks_imported"] += 1

    if dry_run:
        db.rollback()
    else:
        db.commit()
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sqlite",
        action="append",
        default=None,
        help="Path to a legacy SQLite file (repeatable).",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Report without committing."
    )
    args = parser.parse_args()

    paths = [Path(item) for item in (args.sqlite or ["focus.db", "focus 2.db"])]
    reports = []
    with SessionLocal() as db:
        for path in paths:
            if not path.exists():
                print(f"skip: {path} not found", file=sys.stderr)
                continue
            reports.append(import_file(db, path, args.dry_run))

    for report in reports:
        print(
            "{file}: users {users_imported}/{users_total} imported "
            "({users_skipped} skipped), tasks {tasks_imported} imported "
            "({tasks_skipped} skipped)".format(**report)
        )
    if args.dry_run:
        print("Dry run: no changes committed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
