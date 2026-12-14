"""WebSocket connection registry and broadcasts for live sync."""

from __future__ import annotations

import json
import logging

from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[int, set[WebSocket]] = {}

    async def connect(self, user_id: int, websocket: WebSocket) -> None:
        self._connections.setdefault(user_id, set()).add(websocket)

    def disconnect(self, user_id: int, websocket: WebSocket) -> None:
        sockets = self._connections.get(user_id)
        if not sockets:
            return
        sockets.discard(websocket)
        if not sockets:
            self._connections.pop(user_id, None)

    async def send(self, user_id: int, payload: dict) -> None:
        sockets = tuple(self._connections.get(user_id, ()))
        if not sockets:
            return
        message = json.dumps(payload, ensure_ascii=False)
        for socket in sockets:
            try:
                await socket.send_text(message)
            except (RuntimeError, WebSocketDisconnect, OSError):
                self.disconnect(user_id, socket)
            except Exception:  # pragma: no cover - defensive
                logger.exception("WebSocket send failed")
                self.disconnect(user_id, socket)

    async def broadcast(self, user_id: int, event: str, **data) -> None:
        await self.send(user_id, {"type": event, **data})

    def connection_count(self, user_id: int) -> int:
        return len(self._connections.get(user_id, ()))


manager = ConnectionManager()
