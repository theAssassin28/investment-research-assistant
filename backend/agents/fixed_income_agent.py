"""Fixed income analyst agent."""

import logging
from pathlib import Path
from typing import Type

from pydantic import BaseModel

from agents.base_agent import BaseAgent
from agents.schemas import AgentTask, FixedIncomeOutput
from data.fixed_income_data import FixedIncomeDataProvider
from data.data_chunker import chunk_fixed_income_data
from data.data_cache import DataCache
from llm.client import GoogleAIClient
from llm.models import FIXED_INCOME_MODEL

logger = logging.getLogger(__name__)
PROMPTS_DIR = Path(__file__).parent / "prompts"


class FixedIncomeAgent(BaseAgent):
    """Fixed income analyst using Gemini 2.0 Flash."""

    name = "fixed_income_agent"
    display_name = "Fixed Income Analyst"
    model_config = FIXED_INCOME_MODEL

    def __init__(self, llm_client: GoogleAIClient, cache: DataCache | None = None):
        super().__init__(llm_client)
        self._data_provider = FixedIncomeDataProvider(cache)

    async def fetch_data(self, task: AgentTask) -> dict:
        """Fetch bond market data."""
        return await self._data_provider.get_bond_landscape()

    def chunk_data(self, data: dict) -> str:
        """Format fixed income data for the SLM."""
        if not data:
            return "No fixed income data available."
        return chunk_fixed_income_data(data)

    def get_system_prompt(self) -> str:
        return (PROMPTS_DIR / "fixed_income_system.txt").read_text()

    def get_few_shot_examples(self) -> list[dict]:
        raw = (PROMPTS_DIR / "fixed_income_fewshot.txt").read_text()
        parts = raw.split("Assistant: ", 1)
        if len(parts) == 2:
            user_part = parts[0].replace("User: ", "").strip()
            return [{"user": user_part, "assistant": parts[1].strip()}]
        return []

    def get_output_schema(self) -> Type[BaseModel]:
        return FixedIncomeOutput
