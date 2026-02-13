"""Macro indicators data provider."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

import yfinance as yf

from data.data_cache import DataCache

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=5)

# Macro tickers and their display names
INDEX_TICKERS = {
    "^GSPC": "S&P 500",
    "^IXIC": "NASDAQ",
}

YIELD_TICKERS = {
    "^IRX": "3-Month",
    "^FVX": "5-Year",
    "^TNX": "10-Year",
    "^TYX": "30-Year",
}

COMMODITY_TICKERS = {
    "GC=F": "Gold",
    "CL=F": "Crude Oil",
}

VIX_TICKER = "^VIX"
DOLLAR_TICKER = "DX-Y.NYB"


class MacroDataProvider:
    """Provides macro economic indicators via yfinance."""

    def __init__(self, cache: DataCache | None = None):
        self._cache = cache or DataCache()

    async def get_macro_summary(self) -> dict:
        """Get all macro indicators + yield curve analysis."""
        cache_key = "macro:summary"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(_executor, self._fetch_all_sync)
        self._cache.set(cache_key, result, ttl=300)
        return result

    def _fetch_all_sync(self) -> dict:
        """Fetch all macro data synchronously."""
        result = {
            "indices": {},
            "yields": {},
            "commodities": {},
            "vix": None,
            "dollar_index": None,
            "yield_curve_spread": None,
            "yield_curve_classification": None,
        }

        # Market indices
        for ticker, name in INDEX_TICKERS.items():
            data = self._fetch_ticker_data(ticker)
            if data:
                result["indices"][name] = data

        # Treasury yields
        yield_values = {}
        for ticker, name in YIELD_TICKERS.items():
            data = self._fetch_ticker_data(ticker)
            if data:
                result["yields"][name] = data.get("price")
                yield_values[name] = data.get("price")

        # Yield curve analysis
        ten_year = yield_values.get("10-Year")
        three_month = yield_values.get("3-Month")
        if ten_year is not None and three_month is not None:
            spread = ten_year - three_month
            result["yield_curve_spread"] = round(spread, 2)
            if spread > 0.5:
                result["yield_curve_classification"] = "Normal (positive slope)"
            elif spread > -0.1:
                result["yield_curve_classification"] = "Flat"
            else:
                result["yield_curve_classification"] = "Inverted (recession signal)"

        # Commodities
        for ticker, name in COMMODITY_TICKERS.items():
            data = self._fetch_ticker_data(ticker)
            if data:
                result["commodities"][name] = data

        # VIX
        vix_data = self._fetch_ticker_data(VIX_TICKER)
        if vix_data:
            price = vix_data.get("price", 0)
            if price:
                if price < 15:
                    level = "Low volatility"
                elif price < 20:
                    level = "Normal volatility"
                elif price < 30:
                    level = "Elevated volatility"
                else:
                    level = "High volatility / Fear"
                vix_data["level"] = level
            result["vix"] = vix_data

        # Dollar Index
        dxy_data = self._fetch_ticker_data(DOLLAR_TICKER)
        if dxy_data:
            result["dollar_index"] = dxy_data

        return result

    def _fetch_ticker_data(self, ticker: str) -> dict | None:
        """Fetch price and change data for a single ticker."""
        try:
            yf_ticker = yf.Ticker(ticker)
            hist = yf_ticker.history(period="5d")
            if hist is None or hist.empty or len(hist) < 2:
                return None

            current = float(hist["Close"].iloc[-1])
            previous = float(hist["Close"].iloc[-2])
            change_pct = ((current - previous) / previous) * 100

            return {
                "price": round(current, 2),
                "change_pct": f"{change_pct:+.2f}%",
            }
        except Exception as e:
            logger.warning(f"Failed to fetch {ticker}: {e}")
            return None
