"""Format financial data into compact text for SLM consumption.

All numbers are pre-computed in Python. SLMs only interpret and reason.
"""


def _fmt(value, prefix: str = "", suffix: str = "", decimals: int = 2) -> str:
    """Format a numeric value safely."""
    if value is None:
        return "N/A"
    try:
        v = float(value)
        if abs(v) >= 1_000_000_000:
            return f"{prefix}{v / 1_000_000_000:.{decimals}f}B{suffix}"
        if abs(v) >= 1_000_000:
            return f"{prefix}{v / 1_000_000:.{decimals}f}M{suffix}"
        if abs(v) >= 1_000:
            return f"{prefix}{v / 1_000:.{decimals}f}K{suffix}"
        return f"{prefix}{v:.{decimals}f}{suffix}"
    except (ValueError, TypeError):
        return "N/A"


def _pct(value) -> str:
    """Format as percentage."""
    if value is None:
        return "N/A"
    try:
        return f"{float(value) * 100:.1f}%"
    except (ValueError, TypeError):
        return "N/A"


def chunk_equity_data(info: dict, financials: dict | None = None) -> str:
    """Format equity data compactly (~500 tokens max).

    Args:
        info: Stock info dict from yfinance.
        financials: Optional dict with computed financial metrics.
    """
    lines = []
    ticker = info.get("symbol", "N/A")
    name = info.get("longName") or info.get("shortName", "N/A")
    lines.append(f"TICKER: {ticker} | {name}")
    lines.append(f"Sector: {info.get('sector', 'N/A')} | Industry: {info.get('industry', 'N/A')}")
    lines.append(f"Price: ${info.get('currentPrice') or info.get('regularMarketPrice', 'N/A')}")
    lines.append(f"Mkt Cap: {_fmt(info.get('marketCap'), prefix='$')}")
    lines.append(f"P/E: {info.get('trailingPE', 'N/A')} | Fwd P/E: {info.get('forwardPE', 'N/A')}")
    lines.append(f"P/B: {info.get('priceToBook', 'N/A')} | PEG: {info.get('pegRatio', 'N/A')}")
    lines.append(f"EPS: ${info.get('trailingEps', 'N/A')} | Div Yield: {_pct(info.get('dividendYield'))}")
    lines.append(f"Beta: {info.get('beta', 'N/A')}")
    lines.append(f"52W High: ${info.get('fiftyTwoWeekHigh', 'N/A')} | Low: ${info.get('fiftyTwoWeekLow', 'N/A')}")

    # Margins and profitability
    lines.append(f"Gross Margin: {_pct(info.get('grossMargins'))}")
    lines.append(f"Op Margin: {_pct(info.get('operatingMargins'))}")
    lines.append(f"Net Margin: {_pct(info.get('profitMargins'))}")
    lines.append(f"ROE: {_pct(info.get('returnOnEquity'))} | ROA: {_pct(info.get('returnOnAssets'))}")

    # Balance sheet
    lines.append(f"Debt/Equity: {info.get('debtToEquity', 'N/A')}")
    lines.append(f"Current Ratio: {info.get('currentRatio', 'N/A')}")
    lines.append(f"Total Cash: {_fmt(info.get('totalCash'), prefix='$')}")
    lines.append(f"Total Debt: {_fmt(info.get('totalDebt'), prefix='$')}")
    lines.append(f"Free Cash Flow: {_fmt(info.get('freeCashflow'), prefix='$')}")

    # Revenue growth
    lines.append(f"Revenue Growth: {_pct(info.get('revenueGrowth'))}")
    lines.append(f"Earnings Growth: {_pct(info.get('earningsGrowth'))}")

    # Analyst targets
    tp = info.get("targetMeanPrice")
    if tp:
        lines.append(f"Analyst Target: ${tp} (Low: ${info.get('targetLowPrice', 'N/A')}, High: ${info.get('targetHighPrice', 'N/A')})")
        rec = info.get("recommendationKey", "N/A")
        lines.append(f"Recommendation: {rec}")

    if financials:
        if financials.get("revenue_trend"):
            lines.append(f"Revenue Trend: {' -> '.join(str(r) for r in financials['revenue_trend'])}")

    return "\n".join(lines)


def chunk_options_data(chains: dict) -> str:
    """Format options data compactly (~400 tokens max).

    Args:
        chains: Dict with 'calls' and 'puts' lists, each containing
                top strikes by volume per expiry.
    """
    lines = []
    underlying_price = chains.get("underlying_price", "N/A")
    lines.append(f"Underlying Price: ${underlying_price}")

    for side in ["calls", "puts"]:
        data = chains.get(side, [])
        if not data:
            continue
        lines.append(f"\nTop {side.upper()} by Volume:")
        lines.append("Expiry | Strike | Bid | Ask | Vol | OI | DTE | Moneyness")
        for opt in data[:10]:  # Max 10 per side
            lines.append(
                f"{opt.get('expiry', 'N/A')} | "
                f"${opt.get('strike', 'N/A')} | "
                f"${opt.get('bid', 'N/A')} | "
                f"${opt.get('ask', 'N/A')} | "
                f"{opt.get('volume', 'N/A')} | "
                f"{opt.get('open_interest', 'N/A')} | "
                f"{opt.get('dte', 'N/A')}d | "
                f"{opt.get('moneyness', 'N/A')}"
            )

    iv = chains.get("implied_volatility")
    if iv:
        lines.append(f"\nAvg IV: {_pct(iv)}")

    return "\n".join(lines)


def chunk_macro_data(indicators: dict) -> str:
    """Format macro indicators compactly (~350 tokens max).

    Args:
        indicators: Dict with macro economic indicators.
    """
    lines = []
    lines.append("=== MACRO INDICATORS ===")

    # Market indices
    indices = indicators.get("indices", {})
    for name, data in indices.items():
        price = data.get("price", "N/A")
        change = data.get("change_pct", "N/A")
        lines.append(f"{name}: {price} ({change})")

    # Yield curve
    yields_data = indicators.get("yields", {})
    if yields_data:
        lines.append("\n--- Treasury Yields ---")
        for maturity, yld in yields_data.items():
            lines.append(f"{maturity}: {yld}%")

    spread = indicators.get("yield_curve_spread")
    if spread is not None:
        classification = indicators.get("yield_curve_classification", "N/A")
        lines.append(f"10Y-3M Spread: {spread:.2f}% ({classification})")

    # Commodities
    commodities = indicators.get("commodities", {})
    if commodities:
        lines.append("\n--- Commodities ---")
        for name, data in commodities.items():
            lines.append(f"{name}: ${data.get('price', 'N/A')} ({data.get('change_pct', 'N/A')})")

    # VIX
    vix = indicators.get("vix")
    if vix:
        lines.append(f"\nVIX: {vix.get('price', 'N/A')} ({vix.get('level', 'N/A')})")

    # Dollar index
    dxy = indicators.get("dollar_index")
    if dxy:
        lines.append(f"Dollar Index: {dxy.get('price', 'N/A')} ({dxy.get('change_pct', 'N/A')})")

    return "\n".join(lines)


def chunk_fixed_income_data(bonds: dict) -> str:
    """Format fixed income data compactly (~300 tokens max).

    Args:
        bonds: Dict with bond ETF data and spreads.
    """
    lines = []
    lines.append("=== FIXED INCOME LANDSCAPE ===")

    # Bond ETFs
    etfs = bonds.get("etfs", {})
    if etfs:
        lines.append("ETF | Price | Yield | 1Y Return")
        for name, data in etfs.items():
            lines.append(
                f"{name}: ${data.get('price', 'N/A')} | "
                f"Yield: {data.get('yield', 'N/A')}% | "
                f"1Y: {data.get('return_1y', 'N/A')}%"
            )

    # Credit spreads
    spreads = bonds.get("spreads", {})
    if spreads:
        lines.append("\n--- Credit Spreads ---")
        for name, value in spreads.items():
            lines.append(f"{name}: {value}")

    # Duration context
    duration = bonds.get("duration_context")
    if duration:
        lines.append(f"\nRate Environment: {duration}")

    return "\n".join(lines)
