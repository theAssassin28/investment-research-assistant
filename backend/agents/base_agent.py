"""Abstract base class for all expert agents."""

import asyncio
import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Type

from pydantic import BaseModel

from llm.client import GoogleAIClient
from llm.models import ModelConfig
from llm.prompt_builder import PromptBuilder
from llm.output_parser import parse_json_response
from agents.schemas import AgentTask, AgentResult

logger = logging.getLogger(__name__)

# Transient errors worth retrying the full pipeline for
_RETRYABLE_ERRORS = (
    ConnectionError,
    TimeoutError,
    OSError,
    RuntimeError,
)


class BaseAgent(ABC):
    """Abstract base for expert agents in the MoE system.

    Each agent:
    1. Fetches relevant market data
    2. Chunks data into compact text for the SLM
    3. Builds a token-budgeted prompt
    4. Calls the SLM
    5. Parses structured output
    6. Retries on parse failure or transient errors (up to max_retries)
    """

    name: str = ""
    display_name: str = ""
    model_config: ModelConfig
    max_retries: int = 2
    base_retry_delay: float = 1.5

    def __init__(self, llm_client: GoogleAIClient):
        self.llm_client = llm_client

    async def execute(self, task: AgentTask, memory_context: str = "") -> AgentResult:
        """Execute the agent's analysis pipeline with retry on transient failures."""
        start_time = time.time()
        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            try:
                result = await self._run_pipeline(task, memory_context, start_time)
                if attempt > 1:
                    logger.info(f"{self.name}: succeeded on attempt {attempt}")
                return result

            except _RETRYABLE_ERRORS as e:
                last_error = e
                if attempt < self.max_retries:
                    delay = self.base_retry_delay * (2 ** (attempt - 1))
                    logger.warning(
                        f"{self.name}: transient error on attempt {attempt}/{self.max_retries}: {e}. "
                        f"Retrying in {delay:.1f}s"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(f"{self.name}: failed after {self.max_retries} attempts: {e}")

            except Exception as e:
                # Non-retryable errors fail immediately
                logger.error(f"{self.name} failed (non-retryable): {e}")
                return AgentResult(
                    agent_name=self.name,
                    success=False,
                    raw_response="",
                    execution_time=time.time() - start_time,
                    error=str(e),
                )

        # All retry attempts exhausted
        return AgentResult(
            agent_name=self.name,
            success=False,
            raw_response="",
            execution_time=time.time() - start_time,
            error=f"Failed after {self.max_retries} attempts: {last_error}",
        )

    async def _run_pipeline(
        self, task: AgentTask, memory_context: str, start_time: float
    ) -> AgentResult:
        """Single attempt at the full analysis pipeline."""
        # 1. Fetch relevant data
        data = await self.fetch_data(task)

        # 2. Chunk data for SLM
        chunked = self.chunk_data(data)

        # 3. Build prompt
        builder = PromptBuilder(
            system_prompt=self.get_system_prompt(),
            user_query=task.query,
            few_shot_examples=self.get_few_shot_examples(),
            data_context=chunked,
            memory_context=memory_context,
        )
        messages = builder.build(self.model_config.max_context_tokens)

        # 4. Call SLM
        raw = await self.llm_client.generate(self.model_config, messages)

        # 5. Parse structured output
        try:
            parsed = parse_json_response(raw, self.get_output_schema())
            return AgentResult(
                agent_name=self.name,
                success=True,
                parsed_response=parsed.model_dump(),
                raw_response=raw,
                execution_time=time.time() - start_time,
            )
        except ValueError:
            # 6. Retry once with stricter prompt
            logger.warning(f"{self.name}: Parse failed, retrying with strict prompt")
            retry_messages = [
                {
                    "role": "user",
                    "content": (
                        f"{self.get_system_prompt()}\n\n"
                        f"Your previous response could not be parsed. "
                        f"Return ONLY valid JSON matching this schema, with NO other text:\n"
                        f"{self.get_output_schema().model_json_schema()}\n\n"
                        f"<market_data>\n{chunked}\n</market_data>\n\n"
                        f"<query>\n{task.query}\n</query>"
                    ),
                }
            ]
            raw_retry = await self.llm_client.generate(self.model_config, retry_messages)
            parsed = parse_json_response(raw_retry, self.get_output_schema())
            return AgentResult(
                agent_name=self.name,
                success=True,
                parsed_response=parsed.model_dump(),
                raw_response=raw_retry,
                execution_time=time.time() - start_time,
            )

    @abstractmethod
    async def fetch_data(self, task: AgentTask) -> dict:
        """Fetch data relevant to the task."""
        ...

    @abstractmethod
    def chunk_data(self, data: dict) -> str:
        """Format fetched data into compact text for the SLM."""
        ...

    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return the system prompt for this agent."""
        ...

    @abstractmethod
    def get_few_shot_examples(self) -> list[dict]:
        """Return few-shot examples for this agent."""
        ...

    @abstractmethod
    def get_output_schema(self) -> Type[BaseModel]:
        """Return the Pydantic model for structured output."""
        ...
