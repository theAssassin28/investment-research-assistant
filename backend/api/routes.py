"""HTTP API route handlers."""

import logging

from fastapi import APIRouter, HTTPException, Request

from api.schemas import (
    HealthResponse,
    PreferencesResponse,
    PreferenceItem,
    DecisionsResponse,
    DecisionItem,
    FeedbackRequest,
    FeedbackResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse()


@router.get("/memory/preferences", response_model=PreferencesResponse)
async def get_preferences(request: Request):
    """Return current user preferences."""
    preference_store = request.app.state.preference_store
    prefs = await preference_store.get_all()
    items = [
        PreferenceItem(key=k, value=v["value"], confidence=v["confidence"], source=v["source"])
        for k, v in prefs.items()
    ]
    return PreferencesResponse(preferences=items)


@router.get("/memory/decisions", response_model=DecisionsResponse)
async def get_decisions(request: Request, limit: int = 10):
    """Return recent investment decisions."""
    decision_store = request.app.state.decision_store
    decisions = await decision_store.get_recent_decisions(limit=limit)
    items = []
    for d in decisions:
        tickers = d.get("tickers", [])
        if isinstance(tickers, str):
            import json
            try:
                tickers = json.loads(tickers)
            except Exception:
                tickers = []
        items.append(
            DecisionItem(
                decision_type=d.get("decision_type", ""),
                tickers=tickers if isinstance(tickers, list) else [],
                strategy_summary=d.get("strategy_summary", ""),
                confidence=d.get("confidence", 0.0),
                created_at=str(d.get("created_at", "")),
            )
        )
    return DecisionsResponse(decisions=items)


@router.post("/feedback", response_model=FeedbackResponse)
async def submit_feedback(request: Request, feedback: FeedbackRequest):
    """Submit feedback on a chatbot response."""
    db = request.app.state.database
    try:
        await db.execute(
            "INSERT INTO agent_feedback (agent_name, query_summary, response_quality, user_feedback) "
            "VALUES (?, ?, ?, ?)",
            ("system", feedback.message_id, feedback.quality, feedback.comment or ""),
        )
    except Exception as e:
        logger.error(f"Failed to save feedback: {e}")
        raise HTTPException(status_code=500, detail="Failed to save feedback")
    return FeedbackResponse()
