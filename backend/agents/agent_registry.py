"""Agent discovery and registration."""

from typing import Optional

from agents.base_agent import BaseAgent


class AgentRegistry:
    """Maps agent names to instances for lookup by the orchestrator."""

    def __init__(self):
        self._agents: dict[str, BaseAgent] = {}

    def register(self, name: str, agent: BaseAgent) -> None:
        """Register an agent by name."""
        self._agents[name] = agent

    def get(self, name: str) -> Optional[BaseAgent]:
        """Get an agent by name."""
        return self._agents.get(name)

    def list_agents(self) -> list[str]:
        """List all registered agent names."""
        return list(self._agents.keys())

    def get_agent_descriptions(self) -> dict[str, str]:
        """Get display names for all agents (for UI)."""
        return {name: agent.display_name for name, agent in self._agents.items()}
