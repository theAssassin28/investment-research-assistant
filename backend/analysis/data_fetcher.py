"""Centralized yfinance data retrieval with caching."""

import logging
from typing import Any, Optional
from functools import lru_cache
from datetime import datetime, timedelta

import yfinance as yf
import pandas as pd

logger = logging.getLogger(__name__)


class DataFetcher:
    """Fetches and caches stock data from yfinance."""

    def __init__(self, ticker: str):
        self.ticker_symbol = ticker.upper().strip()
        self._yf_ticker = yf.Ticker(self.ticker_symbol)
        self._info: Optional[dict] = None
        self._income_stmt: Optional[pd.DataFrame] = None
        self._balance_sheet: Optional[pd.DataFrame] = None
        self._cashflow: Optional[pd.DataFrame] = None
        self._history_1y: Optional[pd.DataFrame] = None
        self._history_5y: Optional[pd.DataFrame] = None
        self._analyst_targets: Optional[dict] = None
        self._recommendations: Optional[pd.DataFrame] = None

    def validate(self) -> bool:
        """Check if the ticker is valid by attempting to fetch data."""
        try:
            # Try fast_info first (lightweight check)
            fast = self._yf_ticker.fast_info
            if fast and hasattr(fast, 'market_cap') and fast.market_cap:
                return True
        except Exception:
            pass
        try:
            # Fall back to history check
            hist = self._yf_ticker.history(period="5d")
            if hist is not None and not hist.empty:
                return True
        except Exception:
            pass
        try:
            info = self.get_info()
            return info is not None and len(info) > 5
        except Exception:
            return False

    def get_info(self) -> dict[str, Any]:
        """Get the stock info dictionary."""
        if self._info is None:
            try:
                self._info = self._yf_ticker.info or {}
            except Exception as e:
                logger.warning(f"Failed to fetch info for {self.ticker_symbol}: {e}")
                # Try to build partial info from fast_info
                self._info = self._build_fallback_info()
        return self._info

    def _build_fallback_info(self) -> dict[str, Any]:
        """Build partial info dict from fast_info when main info fails."""
        info: dict[str, Any] = {}
        try:
            fast = self._yf_ticker.fast_info
            if fast:
                for attr in ['market_cap', 'currency', 'exchange', 'shares']:
                    try:
                        val = getattr(fast, attr, None)
                        if val is not None:
                            info[attr if attr != 'market_cap' else 'marketCap'] = val
                    except Exception:
                        pass
                try:
                    info['currentPrice'] = fast.last_price
                except Exception:
                    pass
                try:
                    info['fiftyTwoWeekHigh'] = fast.year_high
                    info['fiftyTwoWeekLow'] = fast.year_low
                except Exception:
                    pass
        except Exception as e:
            logger.warning(f"Failed to build fallback info for {self.ticker_symbol}: {e}")
        return info

    def get_income_statement(self) -> Optional[pd.DataFrame]:
        """Get annual income statement."""
        if self._income_stmt is None:
            try:
                self._income_stmt = self._yf_ticker.income_stmt
                if self._income_stmt is not None and self._income_stmt.empty:
                    self._income_stmt = None
            except Exception as e:
                logger.warning(f"Failed to fetch income statement for {self.ticker_symbol}: {e}")
                self._income_stmt = None
        return self._income_stmt

    def get_balance_sheet(self) -> Optional[pd.DataFrame]:
        """Get annual balance sheet."""
        if self._balance_sheet is None:
            try:
                self._balance_sheet = self._yf_ticker.balance_sheet
                if self._balance_sheet is not None and self._balance_sheet.empty:
                    self._balance_sheet = None
            except Exception as e:
                logger.warning(f"Failed to fetch balance sheet for {self.ticker_symbol}: {e}")
                self._balance_sheet = None
        return self._balance_sheet

    def get_cashflow(self) -> Optional[pd.DataFrame]:
        """Get annual cash flow statement."""
        if self._cashflow is None:
            try:
                self._cashflow = self._yf_ticker.cashflow
                if self._cashflow is not None and self._cashflow.empty:
                    self._cashflow = None
            except Exception as e:
                logger.warning(f"Failed to fetch cash flow for {self.ticker_symbol}: {e}")
                self._cashflow = None
        return self._cashflow

    def get_history(self, period: str = "1y") -> Optional[pd.DataFrame]:
        """Get historical price data."""
        cache_attr = f"_history_{period.replace(' ', '')}"
        cached = getattr(self, cache_attr, None)
        if cached is not None:
            return cached

        try:
            history = self._yf_ticker.history(period=period)
            if history is not None and not history.empty:
                setattr(self, cache_attr, history)
                return history
        except Exception as e:
            logger.warning(f"Failed to fetch {period} history for {self.ticker_symbol}: {e}")
        return None

    def get_analyst_targets(self) -> Optional[dict]:
        """Get analyst price targets."""
        if self._analyst_targets is None:
            try:
                targets = self._yf_ticker.analyst_price_targets
                if targets is not None:
                    if isinstance(targets, pd.DataFrame):
                        self._analyst_targets = targets.to_dict()
                    elif isinstance(targets, dict):
                        self._analyst_targets = targets
            except Exception as e:
                logger.warning(f"Failed to fetch analyst targets for {self.ticker_symbol}: {e}")
        return self._analyst_targets

    def get_recommendations(self) -> Optional[pd.DataFrame]:
        """Get analyst recommendations."""
        if self._recommendations is None:
            try:
                self._recommendations = self._yf_ticker.recommendations
                if self._recommendations is not None and self._recommendations.empty:
                    self._recommendations = None
            except Exception as e:
                logger.warning(f"Failed to fetch recommendations for {self.ticker_symbol}: {e}")
        return self._recommendations

    def get_financial_value(self, statement: Optional[pd.DataFrame], row_name: str, column_index: int = 0):
        """Safely extract a value from a financial statement DataFrame."""
        if statement is None:
            return None
        try:
            if row_name in statement.index and column_index < len(statement.columns):
                val = statement.loc[row_name].iloc[column_index]
                if pd.notna(val):
                    return float(val)
        except Exception:
            pass
        return None

    def get_financial_series(self, statement: Optional[pd.DataFrame], row_name: str) -> list[Optional[float]]:
        """Get all available years of a financial metric as a list (most recent first)."""
        if statement is None:
            return []
        try:
            if row_name in statement.index:
                row = statement.loc[row_name]
                return [float(v) if pd.notna(v) else None for v in row]
        except Exception:
            pass
        return []
