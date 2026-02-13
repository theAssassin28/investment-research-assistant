"""Stock data provider wrapping the existing DataFetcher."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from analysis.data_fetcher import DataFetcher
from data.data_cache import DataCache

logger = logging.getLogger(__name__)

# Map themes/sectors to representative tickers
THEME_TICKERS: dict[str, list[str]] = {
    "ai": ["NVDA", "MSFT", "GOOGL", "AVGO", "AMD", "META", "AMZN", "TSM", "PLTR", "CRM"],
    "artificial intelligence": ["NVDA", "MSFT", "GOOGL", "AVGO", "AMD", "META", "AMZN", "TSM", "PLTR", "CRM"],
    "cloud": ["AMZN", "MSFT", "GOOGL", "CRM", "SNOW", "NET", "DDOG"],
    "semiconductor": ["NVDA", "AMD", "AVGO", "TSM", "INTC", "QCOM", "MRVL", "KLAC", "LRCX", "ASML"],
    "cybersecurity": ["CRWD", "PANW", "FTNT", "ZS", "S"],
    "ev": ["TSLA", "RIVN", "NIO", "LI", "XPEV", "F", "GM"],
    "electric vehicle": ["TSLA", "RIVN", "NIO", "LI", "XPEV", "F", "GM"],
    "energy": ["XOM", "CVX", "COP", "SLB", "EOG", "MPC", "PSX", "VLO"],
    "renewable": ["ENPH", "SEDG", "FSLR", "NEE", "RUN", "NOVA"],
    "healthcare": ["UNH", "JNJ", "LLY", "PFE", "ABBV", "MRK", "TMO", "ABT"],
    "biotech": ["AMGN", "GILD", "REGN", "VRTX", "MRNA", "BIIB"],
    "fintech": ["SQ", "PYPL", "AFRM", "SOFI", "NU", "COIN"],
    "bank": ["JPM", "BAC", "WFC", "GS", "MS", "C"],
    "reit": ["AMT", "PLD", "CCI", "SPG", "O", "PSA"],
    "dividend": ["JNJ", "PG", "KO", "PEP", "MMM", "T", "VZ", "XOM"],
    "growth": ["NVDA", "TSLA", "AMZN", "GOOGL", "META", "NFLX", "CRM"],
    "value": ["BRK-B", "JPM", "JNJ", "PG", "XOM", "CVX", "BAC"],
    "defensive": ["JNJ", "PG", "KO", "PEP", "WMT", "CL", "GIS"],
    "magnificent seven": ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"],
    "mag7": ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"],
}

_executor = ThreadPoolExecutor(max_workers=5)


class EquityDataProvider:
    """Provides stock analysis data using the existing DataFetcher."""

    def __init__(self, cache: DataCache | None = None):
        self._cache = cache or DataCache()

    async def get_stock_analysis(self, ticker: str) -> dict:
        """Get comprehensive stock data for a single ticker."""
        cache_key = f"equity:{ticker.upper()}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(_executor, self._fetch_sync, ticker)
            self._cache.set(cache_key, result)
            return result
        except Exception as e:
            logger.error(f"Failed to fetch equity data for {ticker}: {e}")
            return {"ticker": ticker.upper(), "error": str(e)}

    async def get_multiple_stocks(self, tickers: list[str]) -> list[dict]:
        """Fetch data for multiple tickers concurrently."""
        tasks = [self.get_stock_analysis(t) for t in tickers]
        return await asyncio.gather(*tasks)

    async def get_sector_stocks(self, sector_theme: str) -> list[str]:
        """Map a theme or sector name to relevant tickers."""
        key = sector_theme.lower().strip()
        for theme, tickers in THEME_TICKERS.items():
            if theme in key or key in theme:
                return tickers
        # If no theme match, return empty
        return []

    def _fetch_sync(self, ticker: str) -> dict:
        """Synchronous data fetching using DataFetcher."""
        fetcher = DataFetcher(ticker)
        if not fetcher.validate():
            return {"ticker": ticker.upper(), "error": "Invalid ticker"}

        info = fetcher.get_info()
        result = {
            "ticker": ticker.upper(),
            "info": info,
            "financials": {},
        }

        # Income statement metrics
        income = fetcher.get_income_statement()
        if income is not None:
            revenues = fetcher.get_financial_series(income, "Total Revenue")
            result["financials"]["revenue_trend"] = [
                f"${r / 1e9:.1f}B" if r else "N/A" for r in revenues[:4]
            ]

        # Analyst targets
        targets = fetcher.get_analyst_targets()
        if targets:
            result["analyst_targets"] = targets

        return result
