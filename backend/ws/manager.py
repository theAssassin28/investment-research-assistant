"""WebSocket connection manager."""

import json
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Tracks active WebSocket connections per session."""

    def __init__(self):
        self._connections: dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, session_id: str) -> None:
        """Accept and register a WebSocket connection."""
        await websocket.accept()
        self._connections[session_id] = websocket
        logger.info(f"WebSocket connected: session {session_id}")

    async def disconnect(self, session_id: str) -> None:
        """Remove a WebSocket connection."""
        self._connections.pop(session_id, None)
        logger.info(f"WebSocket disconnected: session {session_id}")

    async def send_event(self, session_id: str, event_type: str, data: Any) -> None:
        """Send a typed event to the client."""
        ws = self._connections.get(session_id)
        if ws:
            try:
                await ws.send_json({"type": event_type, "data": data})
            except Exception as e:
                logger.error(f"Failed to send event to {session_id}: {e}")
                await self.disconnect(session_id)

    def is_connected(self, session_id: str) -> bool:
        """Check if a session has an active connection."""
        return session_id in self._connections
