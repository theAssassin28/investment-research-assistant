"""Unified memory retrieval for agent context assembly."""

import re
from typing import Optional

from llm.token_counter import estimate_tokens, truncate_to_budget
from memory.conversation_store import ConversationStore
from memory.decision_store import DecisionStore
from memory.preference_store import PreferenceStore
from memory.agent_context_store import AgentContextStore


class MemoryRetriever:
    """Composes all memory stores into a single retrieval interface."""

    def __init__(
        self,
        conversation_store: ConversationStore,
        decision_store: DecisionStore,
        preference_store: PreferenceStore,
        agent_context_store: AgentContextStore,
    ):
        self._conversations = conversation_store
        self._decisions = decision_store
        self._preferences = preference_store
        self._agent_contexts = agent_context_store

    async def get_context_for_agent(
        self,
        agent_name: str,
        query: str,
        session_id: str,
        token_budget: int = 500,
    ) -> str:
        """Build a formatted memory context string for an agent.

        Assembles from multiple sources, truncated to fit budget:
        1. Recent conversation summary
        2. Related past decisions
        3. User preferences
        4. Agent-specific context notes
        """
        sections: list[str] = []
        remaining = token_budget

        # 1. User preferences (compact, always included)
        prefs = await self._preferences.get_all()
        if prefs:
            pref_lines = ["User Preferences:"]
            for key, val in prefs.items():
                pref_lines.append(f"  {key}: {val['value']}")
            pref_text = "\n".join(pref_lines)
            pref_tokens = estimate_tokens(pref_text)
            if pref_tokens <= remaining:
                sections.append(pref_text)
                remaining -= pref_tokens

        # 2. Recent conversation (last 3 messages)
        if remaining > 50:
            recent = await self._conversations.get_recent(session_id, limit=3)
            if recent:
                conv_lines = ["Recent Context:"]
                for msg in recent:
                    role = msg["role"].capitalize()
                    # Truncate long messages
                    content = msg["content"][:200]
                    conv_lines.append(f"  {role}: {content}")
                conv_text = "\n".join(conv_lines)
                conv_text = truncate_to_budget(conv_text, remaining // 2)
                if conv_text:
                    sections.append(conv_text)
                    remaining -= estimate_tokens(conv_text)

        # 3. Related decisions
        if remaining > 50:
            tickers = self._extract_tickers(query)
            if tickers:
                decisions = await self._decisions.get_related_decisions(tickers, limit=3)
            else:
                decisions = await self._decisions.get_recent_decisions(limit=2)
            if decisions:
                dec_lines = ["Past Decisions:"]
                for d in decisions:
                    t = d.get("tickers", [])
                    ticker_str = ", ".join(t) if isinstance(t, list) else str(t)
                    dec_lines.append(
                        f"  [{d['decision_type']}] {ticker_str}: {d.get('strategy_summary', '')[:100]}"
                    )
                dec_text = "\n".join(dec_lines)
                dec_text = truncate_to_budget(dec_text, remaining // 2)
                if dec_text:
                    sections.append(dec_text)
                    remaining -= estimate_tokens(dec_text)

        # 4. Agent-specific notes
        if remaining > 30:
            agent_ctx = await self._agent_contexts.load(agent_name)
            notes = agent_ctx.get("running_analysis_notes", [])
            if notes:
                note_text = "Agent Notes:\n  " + "\n  ".join(notes[-3:])
                note_text = truncate_to_budget(note_text, remaining)
                if note_text:
                    sections.append(note_text)

        return "\n\n".join(sections) if sections else ""

    def _extract_tickers(self, text: str) -> list[str]:
        """Extract potential ticker symbols from text."""
        # Match 1-5 uppercase letters that look like tickers
        candidates = re.findall(r"\b[A-Z]{1,5}\b", text)
        # Filter common English words
        stop_words = {"I", "A", "THE", "AND", "OR", "FOR", "TO", "IN", "ON", "IS", "IT", "AT", "BY",
                      "AN", "OF", "IF", "DO", "SO", "NO", "UP", "AM", "AS", "MY", "WE", "BE", "HE",
                      "HOW", "ALL", "CAN", "HAS", "MAY", "NOT", "BUT", "ARE", "ITS", "YOU"}
        return [c for c in candidates if c not in stop_words]
