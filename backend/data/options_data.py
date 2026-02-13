"""Options chain data provider."""

import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import yfinance as yf
import pandas as pd

from data.data_cache import DataCache

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=3)


class OptionsDataProvider:
    """Provides options chain data using yfinance."""

    def __init__(self, cache: DataCache | None = None):
        self._cache = cache or DataCache()

    async def get_options_summary(self, ticker: str) -> dict:
        """Get options summary for a ticker.

        Returns nearest and next quarterly expiry chains,
        filtered to most liquid strikes (top 5 by volume per side).
        """
        cache_key = f"options:{ticker.upper()}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(_executor, self._fetch_sync, ticker)
            self._cache.set(cache_key, result)
            return result
        except Exception as e:
            logger.error(f"Failed to fetch options data for {ticker}: {e}")
            return {"ticker": ticker.upper(), "error": str(e), "calls": [], "puts": []}

    def _fetch_sync(self, ticker: str) -> dict:
        """Synchronous options data fetching."""
        yf_ticker = yf.Ticker(ticker)

        try:
            expiries = yf_ticker.options
        except Exception:
            return {"ticker": ticker.upper(), "error": "No options available", "calls": [], "puts": []}

        if not expiries:
            return {"ticker": ticker.upper(), "error": "No expiry dates", "calls": [], "puts": []}

        # Get underlying price
        try:
            info = yf_ticker.info
            price = info.get("currentPrice") or info.get("regularMarketPrice", 0)
        except Exception:
            price = 0

        # Select nearest expiry and next quarterly
        selected_expiries = self._select_expiries(expiries)

        all_calls = []
        all_puts = []

        for expiry in selected_expiries:
            try:
                chain = yf_ticker.option_chain(expiry)
                calls = self._process_chain(chain.calls, expiry, price, "call")
                puts = self._process_chain(chain.puts, expiry, price, "put")
                all_calls.extend(calls)
                all_puts.extend(puts)
            except Exception as e:
                logger.warning(f"Failed to get chain for {ticker} {expiry}: {e}")

        return {
            "ticker": ticker.upper(),
            "underlying_price": round(price, 2) if price else None,
            "calls": all_calls[:5],  # Top 5 by volume
            "puts": all_puts[:5],
            "expiries_used": selected_expiries,
        }

    def _select_expiries(self, expiries: tuple) -> list[str]:
        """Select nearest expiry and next quarterly."""
        selected = []
        if expiries:
            selected.append(expiries[0])  # Nearest

        # Find next quarterly (March, June, Sep, Dec)
        now = datetime.now()
        for exp_str in expiries[1:]:
            try:
                exp_date = datetime.strptime(exp_str, "%Y-%m-%d")
                if exp_date.month in (3, 6, 9, 12) and exp_date > now + timedelta(days=14):
                    selected.append(exp_str)
                    break
            except ValueError:
                continue

        return selected[:2]

    def _process_chain(
        self, df: pd.DataFrame, expiry: str, underlying: float, side: str
    ) -> list[dict]:
        """Process an options chain DataFrame into sorted dicts."""
        if df is None or df.empty:
            return []

        try:
            exp_date = datetime.strptime(expiry, "%Y-%m-%d")
            dte = (exp_date - datetime.now()).days
        except ValueError:
            dte = 0

        records = []
        for _, row in df.iterrows():
            strike = row.get("strike", 0)
            volume = row.get("volume", 0) or 0
            if volume <= 0:
                continue

            # Compute moneyness
            if underlying and underlying > 0:
                moneyness_pct = ((strike - underlying) / underlying) * 100
                if side == "call":
                    moneyness = "ITM" if strike < underlying else ("ATM" if abs(moneyness_pct) < 2 else "OTM")
                else:
                    moneyness = "ITM" if strike > underlying else ("ATM" if abs(moneyness_pct) < 2 else "OTM")
            else:
                moneyness = "N/A"

            bid = row.get("bid", 0) or 0
            ask = row.get("ask", 0) or 0
            spread = round(ask - bid, 2) if ask and bid else None

            records.append({
                "expiry": expiry,
                "strike": round(strike, 2),
                "bid": round(bid, 2),
                "ask": round(ask, 2),
                "spread": spread,
                "volume": int(volume),
                "open_interest": int(row.get("openInterest", 0) or 0),
                "implied_volatility": round(row.get("impliedVolatility", 0) or 0, 4),
                "dte": max(dte, 0),
                "moneyness": moneyness,
                "side": side,
            })

        # Sort by volume descending, return top entries
        records.sort(key=lambda x: x["volume"], reverse=True)
        return records[:5]
