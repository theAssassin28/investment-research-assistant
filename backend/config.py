"""Configuration constants, thresholds, and settings."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

# --- Google AI API ---
GOOGLE_AI_API_KEY = os.getenv("GOOGLE_AI_API_KEY", "")

# --- Model Assignments ---
# These are the model IDs used by each agent (configured in llm/models.py)
ORCHESTRATOR_MODEL_ID = "gemini-2.0-flash-lite"
EQUITY_MODEL_ID = "gemma-3-12b-it"
OPTIONS_MODEL_ID = "gemma-3-12b-it"
MACRO_MODEL_ID = "gemini-2.0-flash"
FIXED_INCOME_MODEL_ID = "gemini-2.0-flash"

# --- Rate Limits (free tier) ---
GEMMA_RPM = 15
FLASH_RPM = 30

# --- Memory Settings ---
MAX_CONVERSATION_HISTORY = 50  # Messages per session to retain
MAX_DECISION_RETENTION = 200   # Total decisions to keep

# --- Timeouts ---
AGENT_TIMEOUT_SECONDS = 30
OVERALL_TIMEOUT_SECONDS = 60

# --- Analysis thresholds (used by equity agent data layer) ---
LARGE_CAP_THRESHOLD = 10_000_000_000  # $10B
MID_CAP_THRESHOLD = 2_000_000_000     # $2B
SMALL_CAP_THRESHOLD = 300_000_000     # $300M

# Financial health thresholds
HEALTHY_CURRENT_RATIO = 1.5
CONCERNING_CURRENT_RATIO = 1.0
HIGH_DEBT_EQUITY = 2.0
VERY_HIGH_DEBT_EQUITY = 3.0
GOOD_ROE = 0.15
EXCELLENT_ROE = 0.20

# Growth thresholds
HIGH_GROWTH_RATE = 0.20
MODERATE_GROWTH_RATE = 0.05
NEGATIVE_GROWTH_RATE = 0.0

# Margin thresholds
STRONG_GROSS_MARGIN = 0.50
WEAK_GROSS_MARGIN = 0.20
STRONG_NET_MARGIN = 0.15
WEAK_NET_MARGIN = 0.05

# Valuation labels
UNDERVALUED = "Potentially Undervalued"
FAIR_VALUE = "Approximately Fair Value"
OVERVALUED = "Potentially Overvalued"

# Sector benchmark P/E ratios
SECTOR_PE_BENCHMARKS: dict[str, float] = {
    "Technology": 30.0,
    "Healthcare": 22.0,
    "Financial Services": 14.0,
    "Financials": 14.0,
    "Consumer Cyclical": 20.0,
    "Consumer Defensive": 22.0,
    "Consumer Staples": 22.0,
    "Industrials": 20.0,
    "Energy": 12.0,
    "Utilities": 18.0,
    "Real Estate": 35.0,
    "Communication Services": 18.0,
    "Basic Materials": 15.0,
    "Materials": 15.0,
}
DEFAULT_SECTOR_PE = 20.0

# Sector benchmark P/B ratios
SECTOR_PB_BENCHMARKS: dict[str, float] = {
    "Technology": 8.0,
    "Healthcare": 4.0,
    "Financial Services": 1.5,
    "Financials": 1.5,
    "Consumer Cyclical": 4.0,
    "Consumer Defensive": 4.0,
    "Consumer Staples": 4.0,
    "Industrials": 3.5,
    "Energy": 1.8,
    "Utilities": 1.8,
    "Real Estate": 2.0,
    "Communication Services": 3.0,
    "Basic Materials": 2.0,
    "Materials": 2.0,
}
DEFAULT_SECTOR_PB = 3.0

# Risk scoring
RISK_LOW_THRESHOLD = 4
RISK_HIGH_THRESHOLD = 7

# Timeouts
TICKER_TIMEOUT_SECONDS = 30

# Disclaimer text
DISCLAIMER_TEXT = (
    "IMPORTANT DISCLAIMER: This chatbot provides AI-generated investment research "
    "using publicly available data and language model analysis. It is intended for "
    "educational and research purposes only and does NOT constitute financial advice, "
    "investment recommendations, or solicitations to buy or sell any securities. "
    "The analysis may contain errors, hallucinations, or outdated information. "
    "Past performance does not guarantee future results. Always consult with a "
    "qualified financial advisor before making any investment decisions."
)
