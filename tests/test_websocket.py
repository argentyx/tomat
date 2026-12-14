"""WebSocket authentication and live-update tests."""

import json


def test_websocket_requires_valid_token(client):
    with client.websocket_connect("/ws") as websocket:
        websocket.send_text("not-a-token")
        # Server closes with policy violation; receiving raises WebSocketDisconnect.
        try:
            websocket.receive_text()
        except Exception:
            return
    # If close was not raised, the test still fails below.
    raise AssertionError("invalid token did not close the socket")


def test_websocket_ready_and_task_broadcast(client, auth):
    token = auth["headers"]["Authorization"].split()[-1]
    with client.websocket_connect("/ws") as websocket:
        websocket.send_text(json.dumps({"token": token}))
        ready = json.loads(websocket.receive_text())
        assert ready["type"] == "ready"
        assert "server_now" in ready

        created = client.post(
            "/api/tasks", json={"title": "Синхронизация"}, headers=auth["headers"]
        )
        assert created.status_code == 201
        event = json.loads(websocket.receive_text())
        assert event["type"] == "tasks_changed"
