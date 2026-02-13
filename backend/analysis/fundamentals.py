"""Stage 2: Fundamental analysis - revenue, margins, balance sheet, strengths/weaknesses."""

import logging
from typing import Optional

from analysis.data_fetcher import DataFetcher
from analysis.utils import (
    extract_float,
    safe_divide,
    format_large_number,
    format_percentage,
    calculate_cagr,
)
from api.schemas import FundamentalsData, ScreeningData
from config import (
    HEALTHY_CURRENT_RATIO,
    CONCERNING_CURRENT_RATIO,
    HIGH_DEBT_EQUITY,
    GOOD_ROE,
    EXCELLENT_ROE,
    HIGH_GROWTH_RATE,
    MODERATE_GROWTH_RATE,
    STRONG_GROSS_MARGIN,
    WEAK_GROSS_MARGIN,
    STRONG_NET_MARGIN,
    WEAK_NET_MARGIN,
)

logger = logging.getLogger(__name__)


class FundamentalAnalyzer:
    """Analyzes financial statements and generates strengths/weaknesses."""

    def __init__(self, fetcher: DataFetcher, screening: ScreeningData):
        self.fetcher = fetcher
        self.screening = screening

    def analyze(self) -> FundamentalsData:
        info = self.fetcher.get_info()
        income = self.fetcher.get_income_statement()
        balance = self.fetcher.get_balance_sheet()
        cashflow = self.fetcher.get_cashflow()

        # Revenue data
        revenues = self.fetcher.get_financial_series(income, "Total Revenue")
        revenue_current = revenues[0] if len(revenues) > 0 else None
        revenue_previous = revenues[1] if len(revenues) > 1 else None
        revenue_growth = safe_divide(
            (revenue_current - revenue_previous) if revenue_current and revenue_previous else None,
            abs(revenue_previous) if revenue_previous else None,
        )

        revenue_trend = [format_large_number(r) for r in revenues[:4]]

        # Margins
        gross_profit = self.fetcher.get_financial_value(income, "Gross Profit")
        operating_income = self.fetcher.get_financial_value(income, "Operating Income")
        net_income = self.fetcher.get_financial_value(income, "Net Income")

        gross_margin = safe_divide(gross_profit, revenue_current)
        operating_margin = safe_divide(operating_income, revenue_current)
        net_margin = safe_divide(net_income, revenue_current)

        # Balance sheet
        total_equity = self.fetcher.get_financial_value(balance, "Stockholders Equity") or \
                       self.fetcher.get_financial_value(balance, "Total Equity Gross Minority Interest")
        total_assets = self.fetcher.get_financial_value(balance, "Total Assets")

        roe = safe_divide(net_income, total_equity)
        roa = safe_divide(net_income, total_assets)

        current_ratio = extract_float(info.get("currentRatio"))
        debt_to_equity = extract_float(info.get("debtToEquity"))
        if debt_to_equity is not None:
            debt_to_equity = round(debt_to_equity / 100, 2) if debt_to_equity > 10 else round(debt_to_equity, 2)

        total_debt = extract_float(info.get("totalDebt"))
        total_cash = extract_float(info.get("totalCash"))

        # Cash flow
        free_cf = extract_float(info.get("freeCashflow"))
        operating_cf = extract_float(info.get("operatingCashflow"))

        # Build strengths and weaknesses
        strengths, weaknesses = self._assess(
            revenue_growth=revenue_growth,
            gross_margin=gross_margin,
            net_margin=net_margin,
            roe=roe,
            current_ratio=current_ratio,
            debt_to_equity=debt_to_equity,
            free_cf=free_cf,
        )

        return FundamentalsData(
            revenue_current=format_large_number(revenue_current),
            revenue_previous=format_large_number(revenue_previous),
            revenue_growth=format_percentage(revenue_growth),
            revenue_trend=revenue_trend,
            gross_margin=format_percentage(gross_margin),
            operating_margin=format_percentage(operating_margin),
            net_margin=format_percentage(net_margin),
            roe=format_percentage(roe),
            roa=format_percentage(roa),
            current_ratio=round(current_ratio, 2) if current_ratio else None,
            debt_to_equity=debt_to_equity,
            total_debt=format_large_number(total_debt),
            total_cash=format_large_number(total_cash),
            free_cash_flow=format_large_number(free_cf),
            operating_cash_flow=format_large_number(operating_cf),
            strengths=strengths,
            weaknesses=weaknesses,
        )

    def _assess(
        self,
        revenue_growth: Optional[float],
        gross_margin: Optional[float],
        net_margin: Optional[float],
        roe: Optional[float],
        current_ratio: Optional[float],
        debt_to_equity: Optional[float],
        free_cf: Optional[float],
    ) -> tuple[list[str], list[str]]:
        strengths: list[str] = []
        weaknesses: list[str] = []

        # Revenue growth
        if revenue_growth is not None:
            if revenue_growth >= HIGH_GROWTH_RATE:
                strengths.append(f"Strong revenue growth ({revenue_growth*100:.1f}%)")
            elif revenue_growth >= MODERATE_GROWTH_RATE:
                strengths.append(f"Positive revenue growth ({revenue_growth*100:.1f}%)")
            elif revenue_growth < 0:
                weaknesses.append(f"Revenue declining ({revenue_growth*100:.1f}%)")

        # Gross margin
        if gross_margin is not None:
            if gross_margin >= STRONG_GROSS_MARGIN:
                strengths.append(f"High gross margin ({gross_margin*100:.1f}%) indicates pricing power")
            elif gross_margin < WEAK_GROSS_MARGIN:
                weaknesses.append(f"Low gross margin ({gross_margin*100:.1f}%) suggests competitive pressure")

        # Net margin
        if net_margin is not None:
            if net_margin >= STRONG_NET_MARGIN:
                strengths.append(f"Strong net profitability ({net_margin*100:.1f}%)")
            elif net_margin < WEAK_NET_MARGIN:
                weaknesses.append(f"Thin net margins ({net_margin*100:.1f}%)")
            if net_margin < 0:
                weaknesses.append("Company is currently unprofitable")

        # ROE
        if roe is not None:
            if roe >= EXCELLENT_ROE:
                strengths.append(f"Excellent return on equity ({roe*100:.1f}%)")
            elif roe >= GOOD_ROE:
                strengths.append(f"Good return on equity ({roe*100:.1f}%)")
            elif roe < 0:
                weaknesses.append("Negative return on equity")

        # Liquidity
        if current_ratio is not None:
            if current_ratio >= HEALTHY_CURRENT_RATIO:
                strengths.append(f"Strong liquidity (current ratio: {current_ratio:.2f})")
            elif current_ratio < CONCERNING_CURRENT_RATIO:
                weaknesses.append(f"Liquidity concern (current ratio: {current_ratio:.2f})")

        # Leverage
        if debt_to_equity is not None:
            if debt_to_equity < 0.5:
                strengths.append("Conservative debt levels")
            elif debt_to_equity > HIGH_DEBT_EQUITY:
                weaknesses.append(f"High leverage (D/E: {debt_to_equity:.2f})")

        # Cash flow
        if free_cf is not None:
            if free_cf > 0:
                strengths.append("Positive free cash flow generation")
            else:
                weaknesses.append("Negative free cash flow")

        return strengths, weaknesses
