"""Model configuration for Google AI Studio models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelConfig:
    """Configuration for a specific LLM model."""

    model_id: str
    max_context_tokens: int
    max_output_tokens: int
    default_temperature: float


# Orchestrator: fast routing and synthesis
ORCHESTRATOR_MODEL = ModelConfig(
    model_id="gemma-3-4b-it",
    max_context_tokens=8192,
    max_output_tokens=2048,
    default_temperature=0.3,
)

# Equity analyst: deeper financial analysis
EQUITY_MODEL = ModelConfig(
    model_id="gemma-3-12b-it",
    max_context_tokens=8192,
    max_output_tokens=4096,
    default_temperature=0.3,
)

# Options analyst: precision for derivatives
OPTIONS_MODEL = ModelConfig(
    model_id="gemma-3-12b-it",
    max_context_tokens=8192,
    max_output_tokens=4096,
    default_temperature=0.2,
)

# Macro analyst: interpretive reasoning
MACRO_MODEL = ModelConfig(
    model_id="gemma-3-12b-it",
    max_context_tokens=8192,
    max_output_tokens=4096,
    default_temperature=0.4,
)

# Fixed income analyst
FIXED_INCOME_MODEL = ModelConfig(
    model_id="gemma-3-12b-it",
    max_context_tokens=8192,
    max_output_tokens=4096,
    default_temperature=0.3,
)
