"""Stage 4: Risk analysis - business, financial, and market risk scoring."""

import logging
from typing import Optional

from analysis.data_fetcher import DataFetcher
from analysis.utils import extract_float
from api.schemas import ScreeningData, FundamentalsData, RiskData
from config import RISK_LOW_THRESHOLD, RISK_HIGH_THRESHOLD

logger = logging.getLogger(__name__)


def _risk_label(score: int) -> str:
    if score <= RISK_LOW_THRESHOLD:
        return "Low"
    elif score <= RISK_HIGH_THRESHOLD:
        return "Medium"
    return "High"


class RiskAnalyzer:
    """Scores business, financial, and market risk."""

    def __init__(self, fetcher: DataFetcher, screening: ScreeningData, fundamentals: FundamentalsData):
        self.fetcher = fetcher
        self.screening = screening
        self.fundamentals = fundamentals

    def analyze(self) -> RiskData:
        business_score, business_factors = self._assess_business_risk()
        financial_score, financial_factors = self._assess_financial_risk()
        market_score, market_factors = self._assess_market_risk()

        overall_score = max(business_score, financial_score, market_score)

        return RiskData(
            business_risk_score=business_score,
            business_risk_label=_risk_label(business_score),
            business_risk_factors=business_factors,
            financial_risk_score=financial_score,
            financial_risk_label=_risk_label(financial_score),
            financial_risk_factors=financial_factors,
            market_risk_score=market_score,
            market_risk_label=_risk_label(market_score),
            market_risk_factors=market_factors,
            overall_risk_score=overall_score,
            overall_risk_label=_risk_label(overall_score),
        )

    def _assess_business_risk(self) -> tuple[int, list[str]]:
        score = 5  # Start at medium
        factors: list[str] = []
        info = self.fetcher.get_info()

        # Market cap (larger = less risky)
        mc = self.screening.market_cap
        if mc is not None:
            if mc >= 50_000_000_000:
                score -= 2
                factors.append("Large/mega cap provides stability")
            elif mc >= 10_000_000_000:
                score -= 1
                factors.append("Large cap with established market position")
            elif mc < 2_000_000_000:
                score += 1
                factors.append("Smaller company with less market influence")
            if mc < 300_000_000:
                score += 1
                factors.append("Micro cap carries elevated business risk")

        # Revenue concentration / diversification (proxy: sector)
        employees = extract_float(info.get("fullTimeEmployees"))
        if employees:
            if employees > 50000:
                factors.append(f"Large workforce ({employees:,.0f}) suggests operational scale")
            elif employees < 1000:
                score += 1
                factors.append(f"Small workforce ({employees:,.0f}) may indicate concentration risk")

        # Strengths/weaknesses as proxy
        n_strengths = len(self.fundamentals.strengths)
        n_weaknesses = len(self.fundamentals.weaknesses)
        if n_weaknesses > n_strengths + 2:
            score += 1
            factors.append("Multiple fundamental weaknesses identified")
        elif n_strengths > n_weaknesses + 2:
            score -= 1
            factors.append("Strong fundamental profile reduces business risk")

        return max(1, min(10, score)), factors

    def _assess_financial_risk(self) -> tuple[int, list[str]]:
        score = 5
        factors: list[str] = []

        # Debt to equity
        de = self.fundamentals.debt_to_equity
        if de is not None:
            if de < 0.3:
                score -= 2
                factors.append(f"Very low leverage (D/E: {de:.2f})")
            elif de < 1.0:
                score -= 1
                factors.append(f"Manageable leverage (D/E: {de:.2f})")
            elif de > 2.0:
                score += 2
                factors.append(f"High leverage (D/E: {de:.2f}) increases financial risk")
            elif de > 1.5:
                score += 1
                factors.append(f"Elevated leverage (D/E: {de:.2f})")

        # Current ratio
        cr = self.fundamentals.current_ratio
        if cr is not None:
            if cr >= 2.0:
                score -= 1
                factors.append(f"Strong liquidity (current ratio: {cr:.2f})")
            elif cr < 1.0:
                score += 2
                factors.append(f"Poor liquidity (current ratio: {cr:.2f}) - may struggle to meet short-term obligations")
            elif cr < 1.5:
                score += 1
                factors.append(f"Adequate but tight liquidity (current ratio: {cr:.2f})")

        # Free cash flow
        if self.fundamentals.free_cash_flow:
            fcf_str = self.fundamentals.free_cash_flow
            if fcf_str.startswith("-"):
                score += 1
                factors.append("Negative free cash flow increases financial risk")
            else:
                score -= 1
                factors.append("Positive free cash flow supports financial stability")

        # Profitability
        if any("unprofitable" in w.lower() for w in self.fundamentals.weaknesses):
            score += 1
            factors.append("Current unprofitability adds financial risk")

        return max(1, min(10, score)), factors

    def _assess_market_risk(self) -> tuple[int, list[str]]:
        score = 5
        factors: list[str] = []

        # Beta
        beta = self.screening.beta
        if beta is not None:
            if beta > 1.5:
                score += 2
                factors.append(f"High beta ({beta:.2f}) indicates above-average market sensitivity")
            elif beta > 1.2:
                score += 1
                factors.append(f"Slightly elevated beta ({beta:.2f})")
            elif beta < 0.8:
                score -= 1
                factors.append(f"Low beta ({beta:.2f}) suggests defensive characteristics")
            else:
                factors.append(f"Beta ({beta:.2f}) near market average")

        # 52-week range position
        price = self.screening.price
        high = self.screening.fifty_two_week_high
        low = self.screening.fifty_two_week_low
        if price and high and low and high != low:
            position = (price - low) / (high - low)
            if position > 0.9:
                score += 1
                factors.append("Trading near 52-week high - limited near-term upside potential")
            elif position < 0.2:
                score += 1
                factors.append("Trading near 52-week low - may indicate ongoing headwinds")
            else:
                factors.append(f"Trading at {position*100:.0f}% of 52-week range")

        # Volume (liquidity risk)
        avg_vol = self.screening.avg_volume
        if avg_vol is not None:
            if avg_vol < 100_000:
                score += 1
                factors.append("Low trading volume may lead to liquidity risk")
            elif avg_vol > 10_000_000:
                score -= 1
                factors.append("High trading volume provides good liquidity")

        return max(1, min(10, score)), factors
