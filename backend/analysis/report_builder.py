"""Assembles the final stock report with executive summary, thesis, and disclaimer."""

import logging
from datetime import datetime, timezone
from typing import Optional

from analysis.data_fetcher import DataFetcher
from analysis.screening import StockScreener
from analysis.fundamentals import FundamentalAnalyzer
from analysis.valuation import ValuationAnalyzer
from analysis.risk import RiskAnalyzer
from api.schemas import StockReport
from config import DISCLAIMER_TEXT

logger = logging.getLogger(__name__)


class ReportBuilder:
    """Orchestrates the full analysis pipeline and assembles the final report."""

    def __init__(self, ticker: str):
        self.ticker = ticker.upper().strip()

    def build(self) -> StockReport:
        fetcher = DataFetcher(self.ticker)

        if not fetcher.validate():
            raise ValueError(f"Could not retrieve data for ticker '{self.ticker}'. It may be invalid or delisted.")

        # Stage 1: Screening
        screener = StockScreener(fetcher)
        screening = screener.screen()

        # Stage 2: Fundamentals
        fundamental_analyzer = FundamentalAnalyzer(fetcher, screening)
        fundamentals = fundamental_analyzer.analyze()

        # Stage 3: Valuation
        valuation_analyzer = ValuationAnalyzer(fetcher, screening)
        valuation = valuation_analyzer.analyze()

        # Stage 4: Risk
        risk_analyzer = RiskAnalyzer(fetcher, screening, fundamentals)
        risk = risk_analyzer.analyze()

        # Generate summary and thesis
        company = screening.company_name or self.ticker
        executive_summary = self._build_summary(company, screening, fundamentals, valuation, risk)
        thesis = self._build_thesis(company, screening, fundamentals, valuation, risk)
        sources = self._build_sources()
        limitations = self._build_limitations(screening, fundamentals)

        return StockReport(
            ticker=self.ticker,
            company_name=company,
            report_date=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            executive_summary=executive_summary,
            screening=screening,
            fundamentals=fundamentals,
            valuation=valuation,
            risk=risk,
            investment_thesis=thesis,
            data_sources=sources,
            limitations=limitations,
            disclaimer=DISCLAIMER_TEXT,
        )

    def _build_summary(self, company, screening, fundamentals, valuation, risk) -> str:
        parts = [f"{company} ({self.ticker})"]

        if screening.sector and screening.industry:
            parts.append(f"operates in the {screening.industry} industry within the {screening.sector} sector.")
        elif screening.sector:
            parts.append(f"operates in the {screening.sector} sector.")
        else:
            parts.append("is a publicly traded company.")

        if screening.market_cap_formatted:
            parts.append(f"With a market capitalization of {screening.market_cap_formatted} ({screening.market_cap_category}),")
        if screening.price:
            parts.append(f"the stock currently trades at ${screening.price:.2f}.")

        if fundamentals.revenue_growth:
            parts.append(f"Recent revenue growth is {fundamentals.revenue_growth}.")

        if valuation.overall_valuation:
            parts.append(f"Our analysis suggests the stock is {valuation.overall_valuation.lower()}.")

        if risk.overall_risk_label:
            parts.append(f"The overall risk profile is assessed as {risk.overall_risk_label}.")

        return " ".join(parts)

    def _build_thesis(self, company, screening, fundamentals, valuation, risk) -> str:
        parts = []

        # Bull case
        if fundamentals.strengths:
            parts.append(f"STRENGTHS: {company} demonstrates several positive attributes including "
                         f"{'; '.join(fundamentals.strengths[:3])}.")

        # Bear case
        if fundamentals.weaknesses:
            parts.append(f"CONCERNS: Key areas to monitor include "
                         f"{'; '.join(fundamentals.weaknesses[:3])}.")

        # Valuation context
        if valuation.overall_valuation and valuation.valuation_details:
            parts.append(f"VALUATION: The stock appears {valuation.overall_valuation.lower()}. "
                         f"{' '.join(valuation.valuation_details[:2])}.")

        # Risk summary
        if risk.overall_risk_label:
            parts.append(f"RISK: Overall risk is {risk.overall_risk_label} "
                         f"(Business: {risk.business_risk_label}, "
                         f"Financial: {risk.financial_risk_label}, "
                         f"Market: {risk.market_risk_label}).")

        if not parts:
            parts.append("Insufficient data to generate a comprehensive investment thesis. "
                         "Consider supplementing this analysis with additional research.")

        return " ".join(parts)

    def _build_sources(self) -> list[str]:
        return [
            "Yahoo Finance (via yfinance) - Real-time and historical market data",
            "Company financial statements (income statement, balance sheet, cash flow)",
            "Analyst consensus estimates and price targets",
            "Historical price data and trading volume",
        ]

    def _build_limitations(self, screening, fundamentals) -> list[str]:
        limitations = [
            "Analysis is based on publicly available data which may have reporting delays",
            "Sector benchmarks are approximate historical averages and may not reflect current conditions",
        ]
        if not screening.pe_ratio:
            limitations.append("P/E ratio unavailable - company may have negative earnings")
        if not fundamentals.revenue_current:
            limitations.append("Revenue data unavailable from financial statements")
        if not fundamentals.free_cash_flow:
            limitations.append("Free cash flow data not available")
        return limitations
