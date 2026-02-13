"""Macro economist and market strategist agent."""

import logging
from pathlib import Path
from typing import Type

from pydantic import BaseModel

from agents.base_agent import BaseAgent
from agents.schemas import AgentTask, MacroAnalysisOutput
from data.macro_data import MacroDataProvider
from data.data_chunker import chunk_macro_data
from data.data_cache import DataCache
from llm.client import GoogleAIClient
from llm.models import MACRO_MODEL

logger = logging.getLogger(__name__)
PROMPTS_DIR = Path(__file__).parent / "prompts"


class MacroAgent(BaseAgent):
    """Macro economist using Gemini 2.0 Flash."""

    name = "macro_agent"
    display_name = "Macro Analyst"
    model_config = MACRO_MODEL

    def __init__(self, llm_client: GoogleAIClient, cache: DataCache | None = None):
        super().__init__(llm_client)
        self._data_provider = MacroDataProvider(cache)

    async def fetch_data(self, task: AgentTask) -> dict:
        """Fetch macro indicators."""
        return await self._data_provider.get_macro_summary()

    def chunk_data(self, data: dict) -> str:
        """Format macro data for the SLM."""
        if not data:
            return "No macro data available."
        return chunk_macro_data(data)

    def get_system_prompt(self) -> str:
        return (PROMPTS_DIR / "macro_system.txt").read_text()

    def get_few_shot_examples(self) -> list[dict]:
        raw = (PROMPTS_DIR / "macro_fewshot.txt").read_text()
        parts = raw.split("Assistant: ", 1)
        if len(parts) == 2:
            user_part = parts[0].replace("User: ", "").strip()
            return [{"user": user_part, "assistant": parts[1].strip()}]
        return []

    def get_output_schema(self) -> Type[BaseModel]:
        return MacroAnalysisOutput
