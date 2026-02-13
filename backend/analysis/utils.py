"""Utility functions for analysis calculations."""

from typing import Optional
import math


def safe_divide(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    """Safely divide two numbers, returning None if division is not possible."""
    if numerator is None or denominator is None:
        return None
    if denominator == 0:
        return None
    return numerator / denominator


def format_large_number(value: Optional[float]) -> Optional[str]:
    """Format a large number into human-readable form (e.g., 1.5T, 200B, 50M)."""
    if value is None:
        return None
    abs_value = abs(value)
    sign = "-" if value < 0 else ""
    if abs_value >= 1_000_000_000_000:
        return f"{sign}${abs_value / 1_000_000_000_000:.2f}T"
    if abs_value >= 1_000_000_000:
        return f"{sign}${abs_value / 1_000_000_000:.2f}B"
    if abs_value >= 1_000_000:
        return f"{sign}${abs_value / 1_000_000:.2f}M"
    if abs_value >= 1_000:
        return f"{sign}${abs_value / 1_000:.2f}K"
    return f"{sign}${abs_value:.2f}"


def calculate_cagr(
    beginning_value: Optional[float],
    ending_value: Optional[float],
    years: int,
) -> Optional[float]:
    """Calculate Compound Annual Growth Rate."""
    if beginning_value is None or ending_value is None or years <= 0:
        return None
    if beginning_value <= 0 or ending_value <= 0:
        return None
    return (ending_value / beginning_value) ** (1 / years) - 1


def format_percentage(value: Optional[float], decimals: int = 2) -> Optional[str]:
    """Format a decimal as a percentage string."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return f"{value * 100:.{decimals}f}%"


def safe_get(data: dict, *keys, default=None):
    """Safely get a nested value from a dictionary."""
    current = data
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, default)
        else:
            return default
        if current is None:
            return default
    return current


def classify_market_cap(market_cap: Optional[float]) -> str:
    """Classify market cap into categories."""
    if market_cap is None:
        return "Unknown"
    if market_cap >= 200_000_000_000:
        return "Mega Cap"
    if market_cap >= 10_000_000_000:
        return "Large Cap"
    if market_cap >= 2_000_000_000:
        return "Mid Cap"
    if market_cap >= 300_000_000:
        return "Small Cap"
    return "Micro Cap"


def extract_float(value) -> Optional[float]:
    """Extract a float from various types (handles numpy, pandas types)."""
    if value is None:
        return None
    try:
        result = float(value)
        if math.isnan(result) or math.isinf(result):
            return None
        return result
    except (ValueError, TypeError):
        return None
