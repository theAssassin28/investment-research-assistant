"""Options strategist agent."""

import logging
from pathlib import Path
from typing import Type

from pydantic import BaseModel

from agents.base_agent import BaseAgent
from agents.schemas import AgentTask, OptionsAnalysisOutput
from data.options_data import OptionsDataProvider
from data.equity_data import EquityDataProvider
from data.data_chunker import chunk_options_data
from data.data_cache import DataCache
from llm.client import GoogleAIClient
from llm.models import OPTIONS_MODEL

logger = logging.getLogger(__name__)
PROMPTS_DIR = Path(__file__).parent / "prompts"


class OptionsAgent(BaseAgent):
    """Senior options strategist using Gemma 3 12B."""

    name = "options_agent"
    display_name = "Options Strategist"
    model_config = OPTIONS_MODEL

    def __init__(self, llm_client: GoogleAIClient, cache: DataCache | None = None):
        super().__init__(llm_client)
        self._options_provider = OptionsDataProvider(cache)
        self._equity_provider = EquityDataProvider(cache)

    async def fetch_data(self, task: AgentTask) -> dict:
        """Fetch options chains and underlying prices."""
        tickers = task.tickers
        if not tickers:
            return {"chains": [], "error": "No tickers specified for options analysis"}

        chains = []
        for ticker in tickers[:3]:  # Max 3 tickers for options
            chain = await self._options_provider.get_options_summary(ticker)
            chains.append(chain)

        return {"chains": chains}

    def chunk_data(self, data: dict) -> str:
        """Format options data for the SLM."""
        chains = data.get("chains", [])
        if not chains:
            return "No options data available."

        chunks = []
        for chain in chains:
            if chain.get("error"):
                chunks.append(f"TICKER: {chain.get('ticker', 'N/A')} — {chain['error']}")
                continue
            chunks.append(chunk_options_data(chain))

        return "\n\n---\n\n".join(chunks)

    def get_system_prompt(self) -> str:
        return (PROMPTS_DIR / "options_system.txt").read_text()

    def get_few_shot_examples(self) -> list[dict]:
        raw = (PROMPTS_DIR / "options_fewshot.txt").read_text()
        parts = raw.split("Assistant: ", 1)
        if len(parts) == 2:
            user_part = parts[0].replace("User: ", "").strip()
            return [{"user": user_part, "assistant": parts[1].strip()}]
        return []

    def get_output_schema(self) -> Type[BaseModel]:
        return OptionsAnalysisOutput
