"""Google AI Studio async client wrapper."""

import asyncio
import logging
import time
from typing import AsyncIterator

from google import genai
from google.genai import types

from llm.models import ModelConfig

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple token-bucket rate limiter per model."""

    def __init__(self):
        self._limits: dict[str, int] = {
            "gemma": 15,        # 15 RPM for Gemma models
            "flash-lite": 30,   # 30 RPM for Flash Lite
            "flash": 30,        # 30 RPM for Flash
        }
        self._windows: dict[str, list[float]] = {}

    def _get_key(self, model_id: str) -> str:
        for key in self._limits:
            if key in model_id:
                return key
        return "flash"  # Default

    async def acquire(self, model_id: str) -> None:
        key = self._get_key(model_id)
        rpm_limit = self._limits[key]
        if key not in self._windows:
            self._windows[key] = []

        now = time.time()
        # Remove timestamps older than 60 seconds
        self._windows[key] = [t for t in self._windows[key] if now - t < 60]

        if len(self._windows[key]) >= rpm_limit:
            wait_time = 60 - (now - self._windows[key][0])
            if wait_time > 0:
                logger.info(f"Rate limit for {key}: waiting {wait_time:.1f}s")
                await asyncio.sleep(wait_time)

        self._windows[key].append(time.time())


class GoogleAIClient:
    """Async client for Google AI Studio API."""

    def __init__(self, api_key: str):
        self._client = genai.Client(api_key=api_key)
        self._rate_limiter = RateLimiter()

    async def generate(
        self,
        model_config: ModelConfig,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Generate a response from the model.

        Args:
            model_config: Model configuration to use.
            messages: List of message dicts with 'role' and 'content'.
            temperature: Override default temperature.
            max_tokens: Override default max output tokens.

        Returns:
            The model's text response.
        """
        temp = temperature if temperature is not None else model_config.default_temperature
        max_out = max_tokens if max_tokens is not None else model_config.max_output_tokens

        # Retry with exponential backoff
        last_error = None
        for attempt in range(3):
            try:
                await self._rate_limiter.acquire(model_config.model_id)

                contents = self._format_messages(messages)
                response = await asyncio.to_thread(
                    self._client.models.generate_content,
                    model=model_config.model_id,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        temperature=temp,
                        max_output_tokens=max_out,
                    ),
                )
                if response.text:
                    return response.text
                return ""

            except Exception as e:
                last_error = e
                wait = (2 ** attempt) + 0.5
                logger.warning(
                    f"API call failed (attempt {attempt + 1}/3) for {model_config.model_id}: {e}. "
                    f"Retrying in {wait:.1f}s"
                )
                if attempt < 2:
                    await asyncio.sleep(wait)

        raise RuntimeError(
            f"Failed after 3 attempts for {model_config.model_id}: {last_error}"
        )

    async def generate_stream(
        self,
        model_config: ModelConfig,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        """Stream a response from the model.

        Yields text chunks as they arrive.
        """
        temp = temperature if temperature is not None else model_config.default_temperature
        max_out = max_tokens if max_tokens is not None else model_config.max_output_tokens

        await self._rate_limiter.acquire(model_config.model_id)

        contents = self._format_messages(messages)

        response = await asyncio.to_thread(
            self._client.models.generate_content_stream,
            model=model_config.model_id,
            contents=contents,
            config=types.GenerateContentConfig(
                temperature=temp,
                max_output_tokens=max_out,
            ),
        )

        for chunk in response:
            if chunk.text:
                yield chunk.text

    def _format_messages(self, messages: list[dict]) -> list[types.Content]:
        """Convert message dicts to Google AI Content objects."""
        contents = []
        for msg in messages:
            role = msg.get("role", "user")
            # Google AI uses 'user' and 'model' roles
            if role == "assistant":
                role = "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part(text=msg["content"])],
                )
            )
        return contents
