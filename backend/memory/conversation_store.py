"""CRUD operations for conversation history."""

import json
from typing import Optional

from memory.database import Database


class ConversationStore:
    """Manages conversation history in SQLite."""

    def __init__(self, db: Database):
        self._db = db

    async def save_message(
        self,
        session_id: str,
        role: str,
        content: str,
        agents_used: list[str] | None = None,
    ) -> None:
        """Save a conversation message."""
        agents_json = json.dumps(agents_used) if agents_used else None
        await self._db.execute(
            "INSERT INTO conversations (session_id, role, content, agents_used) VALUES (?, ?, ?, ?)",
            (session_id, role, content, agents_json),
        )

    async def get_recent(self, session_id: str, limit: int = 10) -> list[dict]:
        """Get the last N messages for a session."""
        rows = await self._db.fetch_all(
            "SELECT role, content, agents_used, created_at FROM conversations "
            "WHERE session_id = ? ORDER BY created_at DESC LIMIT ?",
            (session_id, limit),
        )
        # Reverse to get chronological order
        messages = []
        for row in reversed(rows):
            msg = {
                "role": row["role"],
                "content": row["content"],
                "created_at": row["created_at"],
            }
            if row["agents_used"]:
                msg["agents_used"] = json.loads(row["agents_used"])
            messages.append(msg)
        return messages

    async def search(self, query_keywords: str, limit: int = 5) -> list[dict]:
        """Search past conversations by keyword."""
        # SQLite LIKE-based search across content
        words = query_keywords.strip().split()
        if not words:
            return []

        # Build WHERE clause matching any keyword
        conditions = " OR ".join(["content LIKE ?" for _ in words])
        params = tuple(f"%{w}%" for w in words)

        rows = await self._db.fetch_all(
            f"SELECT session_id, role, content, agents_used, created_at FROM conversations "
            f"WHERE {conditions} ORDER BY created_at DESC LIMIT ?",
            params + (limit,),
        )
        return [dict(row) for row in rows]
