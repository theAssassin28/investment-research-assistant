"""Bond and treasury data provider using bond ETFs."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor

import yfinance as yf

from data.data_cache import DataCache

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=5)

# Bond ETFs and their descriptions
BOND_ETFS = {
    "TLT": "20+ Year Treasury",
    "IEF": "7-10 Year Treasury",
    "SHY": "1-3 Year Treasury",
    "AGG": "Aggregate Bond",
    "LQD": "Investment Grade Corp",
    "HYG": "High Yield Corp",
}


class FixedIncomeDataProvider:
    """Provides bond market data via bond ETFs."""

    def __init__(self, cache: DataCache | None = None):
        self._cache = cache or DataCache()

    async def get_bond_landscape(self) -> dict:
        """Get comprehensive bond market data."""
        cache_key = "fixed_income:landscape"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(_executor, self._fetch_all_sync)
        self._cache.set(cache_key, result, ttl=300)
        return result

    async def get_credit_spreads(self) -> dict:
        """Get credit spread analysis."""
        landscape = await self.get_bond_landscape()
        return landscape.get("spreads", {})

    def _fetch_all_sync(self) -> dict:
        """Fetch all fixed income data synchronously."""
        result = {
            "etfs": {},
            "spreads": {},
            "duration_context": None,
        }

        etf_data = {}
        for ticker, name in BOND_ETFS.items():
            data = self._fetch_etf_data(ticker)
            if data:
                data["name"] = name
                etf_data[ticker] = data
                result["etfs"][ticker] = data

        # Compute credit spreads
        agg_yield = etf_data.get("AGG", {}).get("yield")
        lqd_yield = etf_data.get("LQD", {}).get("yield")
        hyg_yield = etf_data.get("HYG", {}).get("yield")

        if lqd_yield and agg_yield:
            ig_spread = round(lqd_yield - agg_yield, 2)
            result["spreads"]["IG Spread (LQD-AGG)"] = f"{ig_spread:.2f}%"

        if hyg_yield and agg_yield:
            hy_spread = round(hyg_yield - agg_yield, 2)
            result["spreads"]["HY Spread (HYG-AGG)"] = f"{hy_spread:.2f}%"
            if hy_spread > 5:
                result["spreads"]["Credit Stress"] = "Elevated - high yield spreads widening"
            elif hy_spread > 3:
                result["spreads"]["Credit Stress"] = "Moderate"
            else:
                result["spreads"]["Credit Stress"] = "Low - risk appetite strong"

        # Duration context from TLT performance
        tlt = etf_data.get("TLT", {})
        shy = etf_data.get("SHY", {})
        tlt_ret = tlt.get("return_1y")
        shy_ret = shy.get("return_1y")
        if tlt_ret is not None and shy_ret is not None:
            if tlt_ret > shy_ret + 5:
                result["duration_context"] = "Rates falling — long duration outperforming"
            elif tlt_ret < shy_ret - 5:
                result["duration_context"] = "Rates rising — short duration preferred"
            else:
                result["duration_context"] = "Stable rate environment"

        return result

    def _fetch_etf_data(self, ticker: str) -> dict | None:
        """Fetch price, yield, and return data for a bond ETF."""
        try:
            yf_ticker = yf.Ticker(ticker)
            info = yf_ticker.info

            price = info.get("currentPrice") or info.get("regularMarketPrice")
            yld = info.get("yield") or info.get("trailingAnnualDividendYield")

            # 1-year return from history
            hist = yf_ticker.history(period="1y")
            return_1y = None
            if hist is not None and len(hist) > 20:
                start_price = float(hist["Close"].iloc[0])
                end_price = float(hist["Close"].iloc[-1])
                if start_price > 0:
                    return_1y = round(((end_price - start_price) / start_price) * 100, 2)

            return {
                "price": round(float(price), 2) if price else None,
                "yield": round(float(yld) * 100, 2) if yld else None,
                "return_1y": return_1y,
            }
        except Exception as e:
            logger.warning(f"Failed to fetch bond ETF {ticker}: {e}")
            return None
