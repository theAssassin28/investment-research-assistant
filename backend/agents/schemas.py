"""Pydantic models for agent inputs and outputs."""

from pydantic import BaseModel, Field, field_validator
from typing import Any, Optional


# --- Agent I/O ---

class AgentTask(BaseModel):
    """Input to an expert agent."""
    task_id: str
    query: str
    context: dict = Field(default_factory=dict)
    tickers: list[str] = Field(default_factory=list)


class AgentResult(BaseModel):
    """Output from an expert agent."""
    agent_name: str
    success: bool
    parsed_response: dict = Field(default_factory=dict)
    raw_response: str = ""
    execution_time: float = 0.0
    error: Optional[str] = None


# --- Orchestrator ---

class OrchestratorPlan(BaseModel):
    """Routing plan from the orchestrator."""
    agents_needed: list[str] = Field(default_factory=list)
    sub_queries: dict[str, str] = Field(default_factory=dict)
    reasoning: str = ""
    requires_fixed_income: bool = False


# --- Expert Output Schemas ---

class TickerAnalysis(BaseModel):
    """Analysis of a single stock."""
    ticker: str
    thesis: str
    key_metrics: str
    risks: str
    allocation_pct: Optional[float] = None

    @field_validator("allocation_pct", mode="before")
    @classmethod
    def coerce_allocation_pct(cls, v: Any) -> Optional[float]:
        if v is None:
            return None
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, str):
            try:
                return float(v)
            except ValueError:
                return None
        return None


class EquityAnalysisOutput(BaseModel):
    """Structured output from the equity agent."""
    ticker_analyses: list[TickerAnalysis] = Field(default_factory=list)
    sector_thesis: str = ""
    allocation_suggestion: str = ""
    risks: list[str] = Field(default_factory=list)


class OptionsLeg(BaseModel):
    """A single leg of an options strategy."""
    action: str  # buy/sell
    option_type: str  # call/put
    strike: Optional[float] = None
    expiry: Optional[str] = None
    rationale: str = ""


class OptionsStrategy(BaseModel):
    """A recommended options strategy."""
    name: str
    legs: list[OptionsLeg] = Field(default_factory=list)
    max_loss: str = ""
    max_gain: str = ""
    rationale: str = ""


class OptionsAnalysisOutput(BaseModel):
    """Structured output from the options agent."""
    strategies_recommended: list[OptionsStrategy] = Field(default_factory=list)
    hedging_analysis: str = ""
    max_loss_scenarios: list[str] = Field(default_factory=list)
    key_observations: list[str] = Field(default_factory=list)


class MacroAnalysisOutput(BaseModel):
    """Structured output from the macro agent."""
    economic_outlook: str = ""
    key_indicators: list[str] = Field(default_factory=list)
    sector_implications: list[str] = Field(default_factory=list)
    risk_factors: list[str] = Field(default_factory=list)


class FixedIncomeOutput(BaseModel):
    """Structured output from the fixed income agent."""
    yield_environment: str = ""
    credit_conditions: str = ""
    duration_recommendation: str = ""
    allocation_ideas: list[str] = Field(default_factory=list)


# --- WebSocket Events ---

class ChatMessage(BaseModel):
    """A chat message from user or assistant."""
    role: str  # 'user' | 'assistant'
    content: str
    agents_used: list[str] = Field(default_factory=list)
    agent_results: dict = Field(default_factory=dict)
    message_id: Optional[str] = None


class FeedbackRequest(BaseModel):
    """User feedback on a response."""
    message_id: str
    quality: str  # 'good' | 'bad' | 'neutral'
    comment: Optional[str] = None
