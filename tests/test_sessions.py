"""Focus session lifecycle, timer reconciliation and statistics tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import FocusSession


def create_task(client, auth, title="Подготовить доклад"):
    return client.post(
        "/api/tasks", json={"title": title}, headers=auth["headers"]
    ).json()


def force_expired(db, session_id: int) -> None:
    session = db.get(FocusSession, session_id)
    assert session is not None
    session.ends_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()


def start(client, auth, **payload):
    response = client.post("/api/sessions/start", json=payload, headers=auth["headers"])
    assert response.status_code == 201, response.text
    return response.json()


def test_session_lifecycle_pause_resume_cancel(client, auth, db):
    task = create_task(client, auth)
    session = start(client, auth, mode="focus", task_id=task["id"])
    assert session["status"] == "running"
    # Демо-режим: фокус длится 1 минуту (60 c), см. session_service.py.
    assert session["planned_seconds"] == 60
    assert session["task_title"] == "Подготовить доклад"

    active = client.get("/api/sessions/active", headers=auth["headers"]).json()
    assert active["session"]["id"] == session["id"]
    assert active["recently_completed"] is None

    conflict = client.post(
        "/api/sessions/start", json={"mode": "focus"}, headers=auth["headers"]
    )
    assert conflict.status_code == 409

    paused = client.post(
        f"/api/sessions/{session['id']}/pause", headers=auth["headers"]
    )
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"
    assert paused.json()["ends_at"] is None
    assert 0 < paused.json()["remaining_seconds"] <= 60

    resumed = client.post(
        f"/api/sessions/{session['id']}/resume", headers=auth["headers"]
    )
    assert resumed.status_code == 200
    assert resumed.json()["status"] == "running"
    assert resumed.json()["ends_at"] is not None

    cancelled = client.post(
        f"/api/sessions/{session['id']}/cancel", headers=auth["headers"]
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    assert client.get("/api/sessions/active", headers=auth["headers"]).json()["session"] is None
    stats = client.get("/api/stats", headers=auth["headers"]).json()
    assert stats["today"]["sessions"] == 0


def test_complete_before_end_is_rejected(client, auth):
    session = start(client, auth, planned_seconds=60)
    response = client.post(
        f"/api/sessions/{session['id']}/complete", headers=auth["headers"]
    )
    assert response.status_code == 409
    assert "ещё идёт" in response.json()["detail"]


def test_completion_updates_stats_and_suggests_breaks(client, auth, db):
    task = create_task(client, auth)
    task_id = task["id"]

    suggestions = []
    for expected in range(1, 5):
        session = start(client, auth, mode="focus", task_id=task_id, planned_seconds=60)
        force_expired(db, session["id"])
        response = client.post(
            f"/api/sessions/{session['id']}/complete", headers=auth["headers"]
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["session"]["status"] == "completed"
        assert body["stats"]["today"]["sessions"] == expected
        assert body["stats"]["today"]["minutes"] == expected
        suggestions.append(body["suggested_break"])

    assert suggestions == ["short_break", "short_break", "short_break", "long_break"]

    stats = client.get("/api/stats", headers=auth["headers"]).json()
    assert stats["today"]["sessions"] == 4
    assert stats["by_task"][0]["task_id"] == task_id
    assert stats["by_task"][0]["minutes"] == 4

    # Break sessions do not inflate focus statistics.
    break_session = start(client, auth, mode="short_break", planned_seconds=60)
    force_expired(db, break_session["id"])
    completed_break = client.post(
        f"/api/sessions/{break_session['id']}/complete", headers=auth["headers"]
    )
    assert completed_break.status_code == 200
    assert completed_break.json()["suggested_break"] is None
    assert completed_break.json()["stats"]["today"]["sessions"] == 4


def test_active_reconciles_expired_focus(client, auth, db):
    session = start(client, auth, planned_seconds=60)
    force_expired(db, session["id"])

    active = client.get("/api/sessions/active", headers=auth["headers"])
    assert active.status_code == 200
    body = active.json()
    assert body["session"] is None
    assert body["recently_completed"]["id"] == session["id"]
    assert body["recently_completed"]["status"] == "completed"
    assert body["suggested_break"] == "short_break"
    assert body["suggestion_seconds"] == 60

    stats = client.get("/api/stats", headers=auth["headers"]).json()
    assert stats["today"]["sessions"] == 1


def test_start_with_completed_task_rejected_and_foreign_task(client, auth, second_user):
    task = create_task(client, auth)
    client.patch(f"/api/tasks/{task['id']}", json={"completed": True}, headers=auth["headers"])
    response = client.post(
        "/api/sessions/start",
        json={"mode": "focus", "task_id": task["id"]},
        headers=auth["headers"],
    )
    assert response.status_code == 400

    foreign = client.post(
        "/api/sessions/start", json={"mode": "focus", "task_id": 999999}, headers=auth["headers"]
    )
    assert foreign.status_code == 404


def test_session_ownership(client, auth, second_user):
    session = start(client, auth, planned_seconds=60)
    response = client.post(
        f"/api/sessions/{session['id']}/pause", headers=second_user["headers"]
    )
    assert response.status_code == 404


def test_history_list(client, auth, db):
    session = start(client, auth, planned_seconds=60)
    force_expired(db, session["id"])
    client.post(f"/api/sessions/{session['id']}/complete", headers=auth["headers"])
    history = client.get("/api/sessions?limit=10&days=7", headers=auth["headers"])
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["status"] == "completed"


def test_history_keeps_task_title_after_task_delete(client, auth, db):
    task = create_task(client, auth, title="Исчезающая задача")
    session = start(client, auth, mode="focus", task_id=task["id"], planned_seconds=60)
    force_expired(db, session["id"])
    client.post(f"/api/sessions/{session['id']}/complete", headers=auth["headers"])

    deleted = client.delete(f"/api/tasks/{task['id']}", headers=auth["headers"])
    assert deleted.status_code == 200

    history = client.get("/api/sessions", headers=auth["headers"]).json()
    assert history[0]["task_id"] is None
    assert history[0]["task_title"] == "Исчезающая задача"

    stats = client.get("/api/stats", headers=auth["headers"]).json()
    assert stats["today"]["sessions"] == 1
    assert stats["total_minutes"] == 1
