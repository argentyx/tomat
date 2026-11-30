"""Registration, login, legacy endpoints and password-recovery tests."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse


def test_register_login_me(client, user_payload):
    created = client.post("/api/auth/register", json=user_payload)
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["user"]["email"] == "student@example.com"
    assert body["user"]["display_name"] == "Анна"
    assert body["access_token"]

    me = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"}
    )
    assert me.status_code == 200
    assert me.json()["email"] == "student@example.com"

    login = client.post(
        "/api/auth/login",
        json={"email": "STUDENT@example.com", "password": "FocusPass123"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == body["user"]["id"]


def test_register_duplicate_and_validation(client, user_payload):
    assert client.post("/api/auth/register", json=user_payload).status_code == 201
    duplicate = client.post("/api/auth/register", json=user_payload)
    assert duplicate.status_code == 409

    bad_email = client.post(
        "/api/auth/register",
        json={**user_payload, "email": "not-an-email"},
    )
    assert bad_email.status_code == 422

    short_password = client.post(
        "/api/auth/register",
        json={**user_payload, "email": "other@example.com", "password": "123"},
    )
    assert short_password.status_code == 422
    assert "пароль" in short_password.json()["detail"].lower()


def test_login_error_and_unknown_user(client, user_payload):
    client.post("/api/auth/register", json=user_payload)
    wrong = client.post(
        "/api/auth/login",
        json={"email": user_payload["email"], "password": "WrongPass123"},
    )
    assert wrong.status_code == 401
    assert wrong.json()["detail"] == "Неверный email или пароль"

    unknown = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPass123"},
    )
    assert unknown.status_code == 401


def test_protected_endpoint_requires_token(client):
    response = client.get("/api/tasks")
    assert response.status_code == 401


def test_legacy_register_and_form_login(client):
    register = client.post(
        "/api/register", json={"username": "legacy-user", "password": "legacy-pass"}
    )
    assert register.status_code == 201, register.text
    assert register.json()["username"] == "legacy-user"

    login = client.post(
        "/api/login",
        data={"username": "legacy-user", "password": "legacy-pass"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    tasks = client.get("/api/tasks", headers={"Authorization": f"Bearer {token}"})
    assert tasks.status_code == 200


def test_password_reset_flow(client, auth, db):
    forgot = client.post(
        "/api/auth/forgot-password", json={"email": "student@example.com"}
    )
    assert forgot.status_code == 202
    debug_url = forgot.json()["debug_reset_url"]
    assert debug_url and "token=" in debug_url
    token = parse_qs(urlparse(debug_url).query)["token"][0]

    unknown = client.post(
        "/api/auth/forgot-password", json={"email": "nobody@example.com"}
    )
    assert unknown.status_code == 202
    assert unknown.json()["debug_reset_url"] is None

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "ResetPass789"},
    )
    assert reset.status_code == 200, reset.text

    reuse = client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "AnotherPass789"},
    )
    assert reuse.status_code == 400

    assert (
        client.post(
            "/api/auth/login",
            json={"email": "student@example.com", "password": "FocusPass123"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "student@example.com", "password": "ResetPass789"},
        ).status_code
        == 200
    )
    # Old access token is revoked by the password reset.
    assert client.get("/api/tasks", headers=auth["headers"]).status_code == 401
