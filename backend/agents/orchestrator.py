"""MoE Orchestrator — routes queries, dispatches agents, synthesizes responses."""

import asyncio
import json
import logging
import re
import time
import uuid
from pathlib import Path
from typing import AsyncIterator

from llm.client import GoogleAIClient
from llm.models import ORCHESTRATOR_MODEL
from llm.output_parser import parse_json_response
from llm.prompt_builder import PromptBuilder
from agents.agent_registry import AgentRegistry
from agents.schemas import AgentTask, AgentResult, OrchestratorPlan
from memory.memory_retriever import MemoryRetriever
from memory.conversation_store import ConversationStore
from memory.decision_store import DecisionStore
from memory.preference_store import PreferenceStore
from memory.agent_context_store import AgentContextStore

logger = logging.getLogger(__name__)
PROMPTS_DIR = Path(__file__).parent / "prompts"


class Orchestrator:
    """Core Mixture of Experts orchestrator.

    Pipeline:
    1. Route — Flash Lite classifies which agents are needed
    2. Dispatch — run selected agents in parallel
    3. Synthesize — combine expert outputs into coherent response
    4. Persist — save to memory
    """

    def __init__(
        self,
        llm_client: GoogleAIClient,
        registry: AgentRegistry,
        memory_retriever: MemoryRetriever,
        conversation_store: ConversationStore,
        decision_store: DecisionStore,
        preference_store: PreferenceStore,
        agent_context_store: AgentContextStore,
    ):
        self._llm = llm_client
        self._registry = registry
        self._memory = memory_retriever
        self._conversations = conversation_store
        self._decisions = decision_store
        self._preferences = preference_store
        self._agent_contexts = agent_context_store

    async def process_query(
        self, query: str, session_id: str
    ) -> AsyncIterator[dict]:
        """Process a user query through the MoE pipeline.

        Yields events as they occur for real-time streaming to the client.
        """
        # Save user message
        await self._conversations.save_message(session_id, "user", query)

        # Infer preferences from the message
        await self._preferences.infer_from_message(query)

        # Get memory context for routing
        memory_context = await self._memory.get_context_for_agent(
            "orchestrator", query, session_id, token_budget=300
        )

        # 1. Route
        try:
            plan = await self._route(query, memory_context)
            yield {"type": "routing_complete", "data": plan.model_dump()}
        except Exception as e:
            logger.error(f"Routing failed: {e}")
            yield {"type": "error", "data": {"error": f"Failed to route query: {e}"}}
            return

        # 2. Dispatch agents in parallel
        if not plan.agents_needed:
            yield {"type": "error", "data": {"error": "No agents selected for this query"}}
            return

        # Extract tickers from query for task context
        tickers = self._extract_tickers(query)

        agent_tasks = []
        for agent_name in plan.agents_needed:
            agent = self._registry.get(agent_name)
            if not agent:
                logger.warning(f"Agent {agent_name} not found in registry")
                continue

            sub_query = plan.sub_queries.get(agent_name, query)
            task = AgentTask(
                task_id=str(uuid.uuid4())[:8],
                query=sub_query,
                context={"original_query": query, "theme": self._extract_theme(query)},
                tickers=tickers,
            )

            yield {"type": "agent_started", "data": {"agent": agent_name, "display_name": agent.display_name}}

            # Get agent-specific memory
            agent_memory = await self._memory.get_context_for_agent(
                agent_name, query, session_id, token_budget=400
            )
            agent_tasks.append((agent, task, agent_memory))

        # Run all agents concurrently
        async def run_agent(agent, task, memory):
            return await agent.execute(task, memory)

        results: list[AgentResult] = []
        failed_tasks: list[tuple] = []  # (agent, task, memory) for retry

        first_round = [run_agent(a, t, m) for a, t, m in agent_tasks]
        completed = await asyncio.gather(*first_round, return_exceptions=True)

        for i, item in enumerate(completed):
            if isinstance(item, Exception):
                logger.error(f"Agent execution error: {item}")
                failed_tasks.append(agent_tasks[i])
            elif not item.success:
                logger.warning(f"Agent {item.agent_name} failed: {item.error}")
                failed_tasks.append(agent_tasks[i])
            else:
                results.append(item)
                yield {
                    "type": "agent_complete",
                    "data": {
                        "agent": item.agent_name,
                        "success": item.success,
                        "execution_time": round(item.execution_time, 2),
                    },
                }

        # Retry failed agents once
        if failed_tasks:
            retry_names = [a.name for a, _, _ in failed_tasks]
            logger.info(f"Retrying {len(failed_tasks)} failed agent(s): {retry_names}")
            for agent, task, memory in failed_tasks:
                yield {"type": "agent_retry", "data": {"agent": agent.name, "display_name": agent.display_name}}

            retry_round = [run_agent(a, t, m) for a, t, m in failed_tasks]
            retry_completed = await asyncio.gather(*retry_round, return_exceptions=True)

            for i, item in enumerate(retry_completed):
                agent_name = failed_tasks[i][0].name
                if isinstance(item, Exception):
                    logger.error(f"Agent {agent_name} retry failed: {item}")
                    results.append(AgentResult(
                        agent_name=agent_name,
                        success=False,
                        error=str(item),
                    ))
                else:
                    results.append(item)
                    yield {
                        "type": "agent_complete",
                        "data": {
                            "agent": item.agent_name,
                            "success": item.success,
                            "execution_time": round(item.execution_time, 2),
                            "was_retry": True,
                        },
                    }

        # 3. Synthesize
        try:
            synthesis = await self._synthesize(query, results, memory_context)
            yield {"type": "synthesis", "data": {"response": synthesis}}
        except Exception as e:
            logger.error(f"Synthesis failed: {e}")
            # Fall back to concatenating raw results
            fallback = self._fallback_synthesis(results)
            yield {"type": "synthesis", "data": {"response": fallback}}

        # 4. Persist to memory
        agents_used = [r.agent_name for r in results if r.success]
        final_response = synthesis if "synthesis" in dir() else fallback
        await self._save_to_memory(session_id, query, results, final_response, agents_used)

        yield {
            "type": "complete",
            "data": {
                "response": final_response,
                "agents_used": agents_used,
                "message_id": str(uuid.uuid4())[:12],
            },
        }

    async def _route(self, query: str, memory_context: str) -> OrchestratorPlan:
        """Use Flash Lite to determine which agents should handle the query."""
        routing_prompt = (PROMPTS_DIR / "orchestrator_routing.txt").read_text()

        builder = PromptBuilder(
            system_prompt=routing_prompt,
            user_query=query,
            memory_context=memory_context,
        )
        messages = builder.build(ORCHESTRATOR_MODEL.max_context_tokens)

        raw = await self._llm.generate(ORCHESTRATOR_MODEL, messages)
        return parse_json_response(raw, OrchestratorPlan)

    async def _synthesize(
        self, query: str, results: list[AgentResult], memory_context: str
    ) -> str:
        """Combine agent outputs into a coherent response."""
        synthesis_prompt = (PROMPTS_DIR / "orchestrator_synthesis.txt").read_text()

        # Build context from agent results
        agent_outputs = []
        for result in results:
            if result.success:
                agent_outputs.append(
                    f"=== {result.agent_name} ===\n"
                    f"{json.dumps(result.parsed_response, indent=2)}"
                )
            else:
                agent_outputs.append(
                    f"=== {result.agent_name} ===\n"
                    f"FAILED: {result.error}"
                )

        combined_data = "\n\n".join(agent_outputs)

        builder = PromptBuilder(
            system_prompt=synthesis_prompt,
            user_query=f"Original question: {query}\n\nSynthesize the following expert analyses into a coherent response:",
            data_context=combined_data,
            memory_context=memory_context,
        )
        messages = builder.build(ORCHESTRATOR_MODEL.max_context_tokens)

        return await self._llm.generate(ORCHESTRATOR_MODEL, messages, max_tokens=2048)

    def _fallback_synthesis(self, results: list[AgentResult]) -> str:
        """Create a basic synthesis if the LLM synthesis fails."""
        parts = []
        for result in results:
            if result.success:
                parts.append(f"**{result.agent_name}**: {result.raw_response[:500]}")
            else:
                parts.append(f"**{result.agent_name}**: Analysis failed — {result.error}")
        return "\n\n".join(parts) if parts else "I wasn't able to complete the analysis. Please try again."

    async def _save_to_memory(
        self,
        session_id: str,
        query: str,
        results: list[AgentResult],
        response: str,
        agents_used: list[str],
    ) -> None:
        """Persist conversation and decisions to memory."""
        try:
            # Save assistant message
            await self._conversations.save_message(
                session_id, "assistant", response, agents_used
            )

            # Extract and save decisions if any
            tickers = self._extract_tickers(query)
            if tickers:
                await self._decisions.save_decision(
                    session_id=session_id,
                    decision_type="research",
                    tickers=tickers,
                    strategy_summary=response[:200],
                    confidence=0.6,
                )

            # Update agent contexts
            for result in results:
                if result.success and tickers:
                    await self._agent_contexts.add_tickers(result.agent_name, tickers)
                    note = f"Analyzed {', '.join(tickers)} for query: {query[:100]}"
                    await self._agent_contexts.append_note(result.agent_name, note)

        except Exception as e:
            logger.error(f"Failed to save to memory: {e}")

    def _extract_tickers(self, text: str) -> list[str]:
        """Extract ticker symbols from text."""
        candidates = re.findall(r"\b[A-Z]{1,5}\b", text)
        stop_words = {
            "I", "A", "THE", "AND", "OR", "FOR", "TO", "IN", "ON", "IS", "IT", "AT",
            "BY", "AN", "OF", "IF", "DO", "SO", "NO", "UP", "AM", "AS", "MY", "WE",
            "BE", "HE", "HOW", "ALL", "CAN", "HAS", "MAY", "NOT", "BUT", "ARE", "ITS",
            "YOU", "AI", "ETF", "IPO", "CEO", "CFO", "GDP", "CPI", "FED", "SEC",
        }
        return [c for c in candidates if c not in stop_words]

    def _extract_theme(self, text: str) -> str | None:
        """Extract investment theme from text."""
        text_lower = text.lower()
        themes = ["ai", "tech", "semiconductor", "cloud", "ev", "energy", "healthcare",
                   "biotech", "fintech", "bank", "reit", "dividend", "growth", "value",
                   "defensive", "magnificent seven", "mag7", "renewable", "cybersecurity"]
        for theme in themes:
            if theme in text_lower:
                return theme
        return None
