"""User preference management with inference from messages."""

import re
from typing import Optional

from memory.database import Database


# Keywords for inferring preferences from user messages
RISK_KEYWORDS = {
    "conservative": ("risk_tolerance", "conservative"),
    "low risk": ("risk_tolerance", "conservative"),
    "safe": ("risk_tolerance", "conservative"),
    "moderate": ("risk_tolerance", "moderate"),
    "balanced": ("risk_tolerance", "moderate"),
    "aggressive": ("risk_tolerance", "aggressive"),
    "high risk": ("risk_tolerance", "aggressive"),
    "risky": ("risk_tolerance", "aggressive"),
    "growth": ("risk_tolerance", "growth-oriented"),
}

HORIZON_KEYWORDS = {
    "short term": ("investment_horizon", "short-term (<1 year)"),
    "short-term": ("investment_horizon", "short-term (<1 year)"),
    "day trade": ("investment_horizon", "short-term (<1 year)"),
    "swing trade": ("investment_horizon", "short-term (<1 year)"),
    "medium term": ("investment_horizon", "medium-term (1-5 years)"),
    "medium-term": ("investment_horizon", "medium-term (1-5 years)"),
    "long term": ("investment_horizon", "long-term (5+ years)"),
    "long-term": ("investment_horizon", "long-term (5+ years)"),
    "retirement": ("investment_horizon", "long-term (5+ years)"),
    "buy and hold": ("investment_horizon", "long-term (5+ years)"),
}

SECTOR_KEYWORDS = {
    "tech": "Technology",
    "technology": "Technology",
    "ai": "Technology/AI",
    "healthcare": "Healthcare",
    "biotech": "Healthcare/Biotech",
    "energy": "Energy",
    "renewable": "Energy/Renewable",
    "financial": "Financials",
    "real estate": "Real Estate",
}


class PreferenceStore:
    """Manages user preferences with explicit and inferred values."""

    def __init__(self, db: Database):
        self._db = db

    async def set_preference(
        self, key: str, value: str, source: str = "explicit"
    ) -> None:
        """Upsert a user preference."""
        confidence = 0.9 if source == "explicit" else 0.5
        existing = await self._db.fetch_one(
            "SELECT id, confidence, source FROM user_preferences WHERE key = ?",
            (key,),
        )

        if existing:
            # Don't overwrite explicit with inferred
            if existing["source"] == "explicit" and source == "inferred":
                return
            await self._db.execute(
                "UPDATE user_preferences SET value = ?, confidence = ?, source = ?, "
                "updated_at = CURRENT_TIMESTAMP WHERE key = ?",
                (value, confidence, source, key),
            )
        else:
            await self._db.execute(
                "INSERT INTO user_preferences (key, value, confidence, source) VALUES (?, ?, ?, ?)",
                (key, value, confidence, source),
            )

    async def get_all(self) -> dict:
        """Get all current preferences as a dict."""
        rows = await self._db.fetch_all(
            "SELECT key, value, confidence, source FROM user_preferences ORDER BY key"
        )
        return {
            row["key"]: {
                "value": row["value"],
                "confidence": row["confidence"],
                "source": row["source"],
            }
            for row in rows
        }

    async def infer_from_message(self, message: str) -> list[tuple[str, str]]:
        """Extract preferences from a user message.

        Returns list of (key, value) tuples that were inferred and saved.
        """
        message_lower = message.lower()
        inferred = []

        # Check risk tolerance
        for keyword, (key, value) in RISK_KEYWORDS.items():
            if keyword in message_lower:
                await self.set_preference(key, value, source="inferred")
                inferred.append((key, value))
                break

        # Check investment horizon
        for keyword, (key, value) in HORIZON_KEYWORDS.items():
            if keyword in message_lower:
                await self.set_preference(key, value, source="inferred")
                inferred.append((key, value))
                break

        # Check sector interests
        found_sectors = []
        for keyword, sector in SECTOR_KEYWORDS.items():
            if keyword in message_lower:
                found_sectors.append(sector)
        if found_sectors:
            await self.set_preference(
                "sector_interests",
                ", ".join(set(found_sectors)),
                source="inferred",
            )
            inferred.append(("sector_interests", ", ".join(set(found_sectors))))

        return inferred
