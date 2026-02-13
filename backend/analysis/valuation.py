"""Stage 3: Valuation analysis - P/E, P/B, PEG vs sector benchmarks + analyst targets."""

import logging
from typing import Optional

from analysis.data_fetcher import DataFetcher
from analysis.utils import extract_float
from api.schemas import ScreeningData, ValuationData
from config import (
    SECTOR_PE_BENCHMARKS,
    SECTOR_PB_BENCHMARKS,
    DEFAULT_SECTOR_PE,
    DEFAULT_SECTOR_PB,
    UNDERVALUED,
    FAIR_VALUE,
    OVERVALUED,
)

logger = logging.getLogger(__name__)


class ValuationAnalyzer:
    """Compares valuation metrics against sector benchmarks and analyst targets."""

    def __init__(self, fetcher: DataFetcher, screening: ScreeningData):
        self.fetcher = fetcher
        self.screening = screening

    def analyze(self) -> ValuationData:
        info = self.fetcher.get_info()
        sector = self.screening.sector or ""
        pe = self.screening.pe_ratio
        price = self.screening.price

        # P/E vs sector
        sector_pe = SECTOR_PE_BENCHMARKS.get(sector, DEFAULT_SECTOR_PE)
        pe_vs_sector = self._compare_to_benchmark(pe, sector_pe, "P/E")

        # P/B ratio
        pb = extract_float(info.get("priceToBook"))
        sector_pb = SECTOR_PB_BENCHMARKS.get(sector, DEFAULT_SECTOR_PB)
        pb_vs_sector = self._compare_to_benchmark(pb, sector_pb, "P/B")

        # PEG ratio
        peg = extract_float(info.get("pegRatio"))
        peg_assessment = None
        if peg is not None:
            if peg < 1.0:
                peg_assessment = "Favorable (PEG < 1 suggests undervaluation relative to growth)"
            elif peg <= 2.0:
                peg_assessment = "Reasonable (PEG 1-2 suggests fair valuation for growth)"
            else:
                peg_assessment = "Elevated (PEG > 2 may indicate overvaluation relative to growth)"

        # Analyst targets
        targets = self.fetcher.get_analyst_targets()
        target_mean = None
        target_low = None
        target_high = None
        analyst_upside = None

        if targets:
            target_mean = extract_float(targets.get("mean")) or extract_float(targets.get("current"))
            target_low = extract_float(targets.get("low"))
            target_high = extract_float(targets.get("high"))

            if target_mean and price:
                upside = (target_mean - price) / price
                analyst_upside = f"{upside*100:+.1f}%"

        # Overall valuation assessment
        overall, details = self._overall_assessment(
            pe=pe, sector_pe=sector_pe,
            pb=pb, sector_pb=sector_pb,
            peg=peg,
            price=price, target_mean=target_mean,
        )

        return ValuationData(
            pe_vs_sector=pe_vs_sector,
            sector_avg_pe=sector_pe,
            pb_ratio=round(pb, 2) if pb else None,
            pb_vs_sector=pb_vs_sector,
            sector_avg_pb=sector_pb,
            peg_ratio=round(peg, 2) if peg else None,
            peg_assessment=peg_assessment,
            analyst_target_mean=round(target_mean, 2) if target_mean else None,
            analyst_target_low=round(target_low, 2) if target_low else None,
            analyst_target_high=round(target_high, 2) if target_high else None,
            analyst_upside=analyst_upside,
            overall_valuation=overall,
            valuation_details=details,
        )

    def _compare_to_benchmark(
        self, value: Optional[float], benchmark: float, label: str
    ) -> Optional[str]:
        if value is None:
            return None
        ratio = value / benchmark
        if ratio < 0.7:
            return f"{label} ({value:.1f}) is significantly below sector average ({benchmark:.1f})"
        elif ratio < 0.9:
            return f"{label} ({value:.1f}) is below sector average ({benchmark:.1f})"
        elif ratio <= 1.1:
            return f"{label} ({value:.1f}) is near sector average ({benchmark:.1f})"
        elif ratio <= 1.3:
            return f"{label} ({value:.1f}) is above sector average ({benchmark:.1f})"
        else:
            return f"{label} ({value:.1f}) is significantly above sector average ({benchmark:.1f})"

    def _overall_assessment(
        self,
        pe: Optional[float],
        sector_pe: float,
        pb: Optional[float],
        sector_pb: float,
        peg: Optional[float],
        price: Optional[float],
        target_mean: Optional[float],
    ) -> tuple[str, list[str]]:
        signals: list[int] = []  # -1 = undervalued, 0 = fair, 1 = overvalued
        details: list[str] = []

        if pe is not None:
            ratio = pe / sector_pe
            if ratio < 0.8:
                signals.append(-1)
                details.append(f"P/E ratio suggests undervaluation vs sector")
            elif ratio > 1.2:
                signals.append(1)
                details.append(f"P/E ratio suggests premium valuation vs sector")
            else:
                signals.append(0)
                details.append(f"P/E ratio is in line with sector average")

        if peg is not None:
            if peg < 1.0:
                signals.append(-1)
                details.append("PEG ratio indicates attractive growth-adjusted value")
            elif peg > 2.0:
                signals.append(1)
                details.append("PEG ratio indicates expensive relative to growth")
            else:
                signals.append(0)
                details.append("PEG ratio suggests reasonable growth-adjusted valuation")

        if price and target_mean:
            upside = (target_mean - price) / price
            if upside > 0.15:
                signals.append(-1)
                details.append(f"Analyst consensus suggests {upside*100:.0f}% upside")
            elif upside < -0.10:
                signals.append(1)
                details.append(f"Trading above analyst consensus target")
            else:
                signals.append(0)
                details.append("Trading near analyst consensus target")

        if not signals:
            return FAIR_VALUE, ["Insufficient data for valuation assessment"]

        avg_signal = sum(signals) / len(signals)
        if avg_signal <= -0.5:
            return UNDERVALUED, details
        elif avg_signal >= 0.5:
            return OVERVALUED, details
        return FAIR_VALUE, details
