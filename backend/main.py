"""FastAPI application entry point for MoE Investment Research Chatbot."""

import json
import logging

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from config import GOOGLE_AI_API_KEY
from data.data_cache import DataCache
from llm.client import GoogleAIClient
from memory.database import Database
from memory.conversation_store import ConversationStore
from memory.decision_store import DecisionStore
from memory.preference_store import PreferenceStore
from memory.agent_context_store import AgentContextStore
from memory.memory_retriever import MemoryRetriever
from agents.agent_registry import AgentRegistry
from agents.equity_agent import EquityAgent
from agents.options_agent import OptionsAgent
from agents.macro_agent import MacroAgent
from agents.fixed_income_agent import FixedIncomeAgent
from agents.orchestrator import Orchestrator
from ws.manager import ConnectionManager
from ws.handlers import handle_chat_message

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize all services on startup, cleanup on shutdown."""
    # --- Database ---
    db = Database()
    await db.init()
    app.state.database = db

    # --- Memory Stores ---
    conversation_store = ConversationStore(db)
    decision_store = DecisionStore(db)
    preference_store = PreferenceStore(db)
    agent_context_store = AgentContextStore()

    app.state.conversation_store = conversation_store
    app.state.decision_store = decision_store
    app.state.preference_store = preference_store
    app.state.agent_context_store = agent_context_store

    memory_retriever = MemoryRetriever(
        conversation_store, decision_store, preference_store, agent_context_store
    )

    # --- LLM Client ---
    if not GOOGLE_AI_API_KEY:
        raise RuntimeError(
            "GOOGLE_AI_API_KEY not set! Set it in backend/.env. "
            "The chatbot cannot start without it."
        )
    llm_client = GoogleAIClient(GOOGLE_AI_API_KEY)

    # --- Data Cache (shared) ---
    cache = DataCache()

    # --- Agent Registry ---
    registry = AgentRegistry()
    registry.register("equity_agent", EquityAgent(llm_client, cache))
    registry.register("options_agent", OptionsAgent(llm_client, cache))
    registry.register("macro_agent", MacroAgent(llm_client, cache))
    registry.register("fixed_income_agent", FixedIncomeAgent(llm_client, cache))

    app.state.registry = registry

    # --- Orchestrator ---
    orchestrator = Orchestrator(
        llm_client=llm_client,
        registry=registry,
        memory_retriever=memory_retriever,
        conversation_store=conversation_store,
        decision_store=decision_store,
        preference_store=preference_store,
        agent_context_store=agent_context_store,
    )
    app.state.orchestrator = orchestrator

    # --- WebSocket Manager ---
    app.state.ws_manager = ConnectionManager()

    logger.info("MoE Investment Chatbot initialized successfully")
    yield

    # Cleanup
    await db.close()
    logger.info("Shutdown complete")


app = FastAPI(
    title="MoE Investment Research Chatbot",
    description="Mixture of Experts multi-agent investment research system",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time chat."""
    manager: ConnectionManager = app.state.ws_manager
    orchestrator: Orchestrator = app.state.orchestrator

    await manager.connect(websocket, session_id)
    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                text = message.get("message", "")
            except json.JSONDecodeError:
                text = data

            if text.strip():
                await handle_chat_message(session_id, text, orchestrator, manager)

    except WebSocketDisconnect:
        await manager.disconnect(session_id)
    except Exception as e:
        logger.error(f"WebSocket error for {session_id}: {e}")
        await manager.disconnect(session_id)
