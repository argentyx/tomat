"""Task CRUD, filters, search, sorting and ownership tests."""

from __future__ import annotations

from datetime import date, timedelta


def create_task(client, auth, **payload):
    response = client.post("/api/tasks", json=payload, headers=auth["headers"])
    assert response.status_code == 201, response.text
    return response.json()


def test_task_crud_and_sorting(client, auth):
    first = create_task(
        client, auth, title="  Подготовить   доклад  ", due_date="2026-10-22"
    )
    assert first["title"] == "Подготовить доклад"
    assert first["due_date"] == "2026-10-22"
    assert first["completed"] is False

    second = create_task(client, auth, title="Решить задачи")
    third = create_task(client, auth, title="Прочитать главу", due_date="2026-10-24")

    listed = client.get("/api/tasks", headers=auth["headers"])
    assert listed.status_code == 200
    assert len(listed.json()) == 3
    # Newest first, due-date sorting puts dated tasks before undated ones.
    assert listed.json()[0]["id"] == third["id"]

    by_due = client.get("/api/tasks?sort=due", headers=auth["headers"]).json()
    assert [item["id"] for item in by_due][:2] == [first["id"], third["id"]]
    assert by_due[-1]["id"] == second["id"]

    by_title = client.get("/api/tasks?sort=title", headers=auth["headers"]).json()
    assert [item["title"] for item in by_title] == sorted(
        item["title"] for item in by_title
    )

    updated = client.patch(
        f"/api/tasks/{second['id']}",
        json={"title": "Решить задачи и тесты", "due_date": "2026-11-01"},
        headers=auth["headers"],
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Решить задачи и тесты"

    completed = client.patch(
        f"/api/tasks/{second['id']}", json={"completed": True}, headers=auth["headers"]
    )
    assert completed.json()["completed"] is True
    assert completed.json()["completed_at"] is not None

    reopened = client.patch(
        f"/api/tasks/{second['id']}", json={"completed": False}, headers=auth["headers"]
    )
    assert reopened.json()["completed_at"] is None

    deleted = client.delete(f"/api/tasks/{first['id']}", headers=auth["headers"])
    assert deleted.status_code == 200
    assert client.get("/api/tasks", headers=auth["headers"]).json()[0]["id"] == third["id"]


def test_task_filters_and_search(client, auth):
    create_task(client, auth, title="Сделать 100% отчёта")
    create_task(client, auth, title="Проверить under_score")
    done = create_task(client, auth, title="Готово")
    client.patch(f"/api/tasks/{done['id']}", json={"completed": True}, headers=auth["headers"])

    active = client.get("/api/tasks?status=active", headers=auth["headers"]).json()
    assert len(active) == 2
    completed = client.get(
        "/api/tasks?status=completed", headers=auth["headers"]
    ).json()
    assert len(completed) == 1

    percent = client.get("/api/tasks?q=100%25", headers=auth["headers"]).json()
    assert len(percent) == 1
    underscore = client.get("/api/tasks?q=under_score", headers=auth["headers"]).json()
    assert len(underscore) == 1
    none = client.get("/api/tasks?q=zzz", headers=auth["headers"]).json()
    assert none == []


def test_delete_completed(client, auth):
    one = create_task(client, auth, title="Одна")
    two = create_task(client, auth, title="Две")
    client.patch(f"/api/tasks/{one['id']}", json={"completed": True}, headers=auth["headers"])
    client.patch(f"/api/tasks/{two['id']}", json={"completed": True}, headers=auth["headers"])
    remaining = create_task(client, auth, title="Осталась")

    response = client.delete("/api/tasks/completed", headers=auth["headers"])
    assert response.status_code == 200
    listed = client.get("/api/tasks", headers=auth["headers"]).json()
    assert [item["id"] for item in listed] == [remaining["id"]]


def test_legacy_toggle_without_body(client, auth):
    task = create_task(client, auth, title="Переключить")
    toggled = client.put(f"/api/tasks/{task['id']}", headers=auth["headers"])
    assert toggled.status_code == 200
    assert toggled.json()["completed"] is True


def test_task_validation(client, auth):
    blank = client.post("/api/tasks", json={"title": "   "}, headers=auth["headers"])
    assert blank.status_code == 422
    too_long = client.post(
        "/api/tasks", json={"title": "x" * 256}, headers=auth["headers"]
    )
    assert too_long.status_code == 422
    bad_filter = client.get("/api/tasks?status=nope", headers=auth["headers"])
    assert bad_filter.status_code == 422


def test_task_ownership_isolation(client, auth, second_user):
    task = create_task(client, auth, title="Секретная задача")
    assert (
        client.get(f"/api/tasks/{task['id']}", headers=second_user["headers"]).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/tasks/{task['id']}",
            json={"title": "Взлом"},
            headers=second_user["headers"],
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/tasks/{task['id']}", headers=second_user["headers"]
        ).status_code
        == 404
    )
    assert (
        client.get("/api/tasks", headers=second_user["headers"]).json() == []
    )


def test_due_date_can_be_cleared(client, auth):
    task = create_task(
        client, auth, title="С дедлайном", due_date=(date.today() + timedelta(days=2)).isoformat()
    )
    cleared = client.patch(
        f"/api/tasks/{task['id']}", json={"due_date": None}, headers=auth["headers"]
    )
    assert cleared.status_code == 200
    assert cleared.json()["due_date"] is None
