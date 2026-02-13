"""WebSocket message handlers."""

import json
import logging

from ws.manager import ConnectionManager
from agents.orchestrator import Orchestrator

logger = logging.getLogger(__name__)


async def handle_chat_message(
    session_id: str,
    message: str,
    orchestrator: Orchestrator,
    manager: ConnectionManager,
) -> None:
    """Handle an incoming chat message from the WebSocket.

    Streams orchestrator events back to the client in real-time.
    """
    try:
        # Acknowledge receipt
        await manager.send_event(session_id, "processing", {"message": "Analyzing your query..."})

        # Process through the orchestrator pipeline
        async for event in orchestrator.process_query(message, session_id):
            event_type = event.get("type", "unknown")
            event_data = event.get("data", {})

            # Stream each event to the client
            await manager.send_event(session_id, event_type, event_data)

            # Log progress
            if event_type == "routing_complete":
                agents = event_data.get("agents_needed", [])
                logger.info(f"Session {session_id}: routing to {agents}")
            elif event_type == "agent_complete":
                agent = event_data.get("agent", "unknown")
                logger.info(f"Session {session_id}: {agent} complete")
            elif event_type == "complete":
                logger.info(f"Session {session_id}: pipeline complete")

    except Exception as e:
        logger.error(f"Error handling message for {session_id}: {e}")
        await manager.send_event(session_id, "error", {"error": str(e)})
