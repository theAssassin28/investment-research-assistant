"""Equity research analyst agent."""

import logging
from pathlib import Path
from typing import Type

from pydantic import BaseModel

from agents.base_agent import BaseAgent
from agents.schemas import AgentTask, EquityAnalysisOutput
from data.equity_data import EquityDataProvider
from data.data_chunker import chunk_equity_data
from data.data_cache import DataCache
from llm.client import GoogleAIClient
from llm.models import EQUITY_MODEL

logger = logging.getLogger(__name__)
PROMPTS_DIR = Path(__file__).parent / "prompts"


class EquityAgent(BaseAgent):
    """Senior equity research analyst using Gemma 3 12B."""

    name = "equity_agent"
    display_name = "Equity Analyst"
    model_config = EQUITY_MODEL

    def __init__(self, llm_client: GoogleAIClient, cache: DataCache | None = None):
        super().__init__(llm_client)
        self._data_provider = EquityDataProvider(cache)

    async def fetch_data(self, task: AgentTask) -> dict:
        """Fetch stock data for all tickers in the task."""
        tickers = task.tickers
        if not tickers:
            # Try to get tickers from context (e.g., theme mapping)
            theme = task.context.get("theme")
            if theme:
                tickers = await self._data_provider.get_sector_stocks(theme)
                tickers = tickers[:5]  # Limit to 5

        if not tickers:
            return {"stocks": [], "error": "No tickers specified"}

        stocks = await self._data_provider.get_multiple_stocks(tickers)
        return {"stocks": stocks}

    def chunk_data(self, data: dict) -> str:
        """Format stock data compactly for the SLM."""
        stocks = data.get("stocks", [])
        if not stocks:
            return "No stock data available."

        chunks = []
        for stock in stocks:
            if stock.get("error"):
                chunks.append(f"TICKER: {stock.get('ticker', 'N/A')} — Error: {stock['error']}")
                continue
            info = stock.get("info", {})
            financials = stock.get("financials")
            chunks.append(chunk_equity_data(info, financials))

        return "\n\n---\n\n".join(chunks)

    def get_system_prompt(self) -> str:
        return (PROMPTS_DIR / "equity_system.txt").read_text()

    def get_few_shot_examples(self) -> list[dict]:
        raw = (PROMPTS_DIR / "equity_fewshot.txt").read_text()
        # Parse the single example
        parts = raw.split("Assistant: ", 1)
        if len(parts) == 2:
            user_part = parts[0].replace("User: ", "").strip()
            return [{"user": user_part, "assistant": parts[1].strip()}]
        return []

    def get_output_schema(self) -> Type[BaseModel]:
        return EquityAnalysisOutput
