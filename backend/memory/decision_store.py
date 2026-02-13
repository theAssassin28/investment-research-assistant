"""CRUD operations for investment decisions."""

import json
from typing import Optional

from memory.database import Database


class DecisionStore:
    """Manages investment decision history in SQLite."""

    def __init__(self, db: Database):
        self._db = db

    async def save_decision(
        self,
        session_id: str,
        decision_type: str,
        tickers: list[str] | None,
        strategy_summary: str,
        confidence: float = 0.5,
    ) -> None:
        """Save an investment decision."""
        tickers_json = json.dumps(tickers) if tickers else None
        await self._db.execute(
            "INSERT INTO decisions (session_id, decision_type, tickers, strategy_summary, confidence) "
            "VALUES (?, ?, ?, ?, ?)",
            (session_id, decision_type, tickers_json, strategy_summary, confidence),
        )

    async def get_related_decisions(
        self, tickers: list[str], limit: int = 5
    ) -> list[dict]:
        """Get past decisions involving any of the given tickers."""
        if not tickers:
            return []

        conditions = " OR ".join(["tickers LIKE ?" for _ in tickers])
        params = tuple(f"%{t}%" for t in tickers)

        rows = await self._db.fetch_all(
            f"SELECT decision_type, tickers, strategy_summary, confidence, created_at "
            f"FROM decisions WHERE {conditions} ORDER BY created_at DESC LIMIT ?",
            params + (limit,),
        )
        results = []
        for row in rows:
            d = dict(row)
            if d.get("tickers"):
                d["tickers"] = json.loads(d["tickers"])
            results.append(d)
        return results

    async def get_recent_decisions(self, limit: int = 10) -> list[dict]:
        """Get the most recent decisions across all sessions."""
        rows = await self._db.fetch_all(
            "SELECT session_id, decision_type, tickers, strategy_summary, confidence, created_at "
            "FROM decisions ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        results = []
        for row in rows:
            d = dict(row)
            if d.get("tickers"):
                d["tickers"] = json.loads(d["tickers"])
            results.append(d)
        return results

    async def update_outcome(self, decision_id: int, outcome: str) -> None:
        """Update the outcome/feedback for a decision."""
        await self._db.execute(
            "UPDATE decisions SET outcome = ? WHERE id = ?",
            (outcome, decision_id),
        )
