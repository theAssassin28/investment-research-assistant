"""Pydantic request/response models for the HTTP API."""

from pydantic import BaseModel, Field
from typing import Optional


# --- Health ---

class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "moe-investment-chatbot"


# --- Memory API ---

class PreferenceItem(BaseModel):
    key: str
    value: str
    confidence: float
    source: str


class PreferencesResponse(BaseModel):
    preferences: list[PreferenceItem] = Field(default_factory=list)


class DecisionItem(BaseModel):
    decision_type: str
    tickers: list[str] = Field(default_factory=list)
    strategy_summary: str = ""
    confidence: float = 0.0
    created_at: str = ""


class DecisionsResponse(BaseModel):
    decisions: list[DecisionItem] = Field(default_factory=list)


# --- Feedback ---

class FeedbackRequest(BaseModel):
    message_id: str
    quality: str  # 'good' | 'bad' | 'neutral'
    comment: Optional[str] = None


class FeedbackResponse(BaseModel):
    status: str = "ok"
