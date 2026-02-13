"""Stage 1: Basic stock screening - price, market cap, P/E, sector, etc."""

import logging
from typing import Optional

from analysis.data_fetcher import DataFetcher
from analysis.utils import (
    extract_float,
    format_large_number,
    format_percentage,
    classify_market_cap,
)
from api.schemas import ScreeningData

logger = logging.getLogger(__name__)


class StockScreener:
    """Extracts basic screening data from yfinance info."""

    def __init__(self, fetcher: DataFetcher):
        self.fetcher = fetcher

    def screen(self) -> ScreeningData:
        info = self.fetcher.get_info()

        price = extract_float(info.get("currentPrice")) or extract_float(info.get("regularMarketPrice"))
        market_cap = extract_float(info.get("marketCap"))
        pe_ratio = extract_float(info.get("trailingPE"))
        forward_pe = extract_float(info.get("forwardPE"))
        eps = extract_float(info.get("trailingEps"))
        dividend_yield = extract_float(info.get("dividendYield"))
        beta = extract_float(info.get("beta"))

        return ScreeningData(
            price=price,
            currency=info.get("currency", "USD"),
            market_cap=market_cap,
            market_cap_formatted=format_large_number(market_cap),
            market_cap_category=classify_market_cap(market_cap),
            pe_ratio=round(pe_ratio, 2) if pe_ratio else None,
            forward_pe=round(forward_pe, 2) if forward_pe else None,
            eps=round(eps, 2) if eps else None,
            dividend_yield=f"{dividend_yield:.2f}%" if dividend_yield is not None else None,
            volume=extract_float(info.get("volume")),
            avg_volume=extract_float(info.get("averageVolume")),
            fifty_two_week_high=extract_float(info.get("fiftyTwoWeekHigh")),
            fifty_two_week_low=extract_float(info.get("fiftyTwoWeekLow")),
            sector=info.get("sector"),
            industry=info.get("industry"),
            company_name=info.get("longName") or info.get("shortName"),
            exchange=info.get("exchange"),
            beta=round(beta, 2) if beta else None,
        )
