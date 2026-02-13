"""Per-agent persistent context stored as JSON files."""

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

CONTEXTS_DIR = Path(__file__).parent.parent / "db" / "agent_contexts"


class AgentContextStore:
    """Manages per-agent JSON context files."""

    def __init__(self, contexts_dir: Path | None = None):
        self._dir = contexts_dir or CONTEXTS_DIR
        self._dir.mkdir(parents=True, exist_ok=True)

    def _path(self, agent_name: str) -> Path:
        safe_name = agent_name.replace("/", "_").replace("\\", "_")
        return self._dir / f"{safe_name}.json"

    def _default_context(self) -> dict:
        return {
            "tickers_discussed": [],
            "analysis_history": [],
            "running_analysis_notes": [],
            "portfolio_context": {},
        }

    async def load(self, agent_name: str) -> dict:
        """Load an agent's context, returning defaults if none exists."""
        path = self._path(agent_name)
        if not path.exists():
            return self._default_context()
        try:
            return json.loads(path.read_text())
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Failed to load context for {agent_name}: {e}")
            return self._default_context()

    async def save(self, agent_name: str, context: dict) -> None:
        """Save an agent's full context."""
        path = self._path(agent_name)
        try:
            path.write_text(json.dumps(context, indent=2, default=str))
        except OSError as e:
            logger.error(f"Failed to save context for {agent_name}: {e}")

    async def append_note(self, agent_name: str, note: str) -> None:
        """Add a note to an agent's running analysis notes."""
        context = await self.load(agent_name)
        notes = context.get("running_analysis_notes", [])
        notes.append(note)
        # Keep only last 50 notes
        context["running_analysis_notes"] = notes[-50:]
        await self.save(agent_name, context)

    async def add_tickers(self, agent_name: str, tickers: list[str]) -> None:
        """Add tickers to an agent's discussed tickers list."""
        context = await self.load(agent_name)
        existing = set(context.get("tickers_discussed", []))
        existing.update(t.upper() for t in tickers)
        context["tickers_discussed"] = sorted(existing)
        await self.save(agent_name, context)
