"""Token-budget-aware prompt assembly."""

from llm.token_counter import estimate_tokens, truncate_to_budget


class PromptBuilder:
    """Builds LLM prompts within a token budget.

    Priority order (highest to lowest):
    1. System prompt (never truncated)
    2. User query (never truncated)
    3. Few-shot examples
    4. Data context
    5. Memory context (truncated first)
    """

    def __init__(
        self,
        system_prompt: str,
        user_query: str,
        few_shot_examples: list[dict] | None = None,
        data_context: str = "",
        memory_context: str = "",
    ):
        self.system_prompt = system_prompt
        self.user_query = user_query
        self.few_shot_examples = few_shot_examples or []
        self.data_context = data_context
        self.memory_context = memory_context

    def build(self, token_budget: int) -> list[dict]:
        """Assemble messages list, truncating to fit budget.

        Returns list of dicts with 'role' and 'content' keys,
        compatible with Google AI chat format.
        """
        messages: list[dict] = []

        # System prompt — always included
        system_tokens = estimate_tokens(self.system_prompt)

        # User query — always included
        query_tokens = estimate_tokens(self.user_query)

        # Reserved for system + query
        reserved = system_tokens + query_tokens
        remaining = token_budget - reserved

        if remaining < 0:
            # Budget too small, include only essentials
            messages.append({"role": "user", "content": self.user_query})
            return messages

        # Few-shot examples
        few_shot_text = ""
        few_shot_tokens = 0
        for example in self.few_shot_examples:
            ex_text = f"User: {example.get('user', '')}\nAssistant: {example.get('assistant', '')}\n\n"
            ex_tokens = estimate_tokens(ex_text)
            if few_shot_tokens + ex_tokens <= remaining * 0.3:  # Cap at 30% of remaining
                few_shot_text += ex_text
                few_shot_tokens += ex_tokens

        remaining -= few_shot_tokens

        # Data context — gets up to 50% of what's left
        data_budget = int(remaining * 0.6)
        data_text = truncate_to_budget(self.data_context, data_budget) if self.data_context else ""
        data_tokens = estimate_tokens(data_text)
        remaining -= data_tokens

        # Memory context — gets whatever's left
        memory_text = truncate_to_budget(self.memory_context, remaining) if self.memory_context else ""

        # Assemble the user message with all context sections
        user_content_parts = []

        if self.data_context:
            user_content_parts.append(f"<market_data>\n{data_text}\n</market_data>")

        if memory_text:
            user_content_parts.append(f"<memory>\n{memory_text}\n</memory>")

        if few_shot_text:
            user_content_parts.append(f"<examples>\n{few_shot_text}</examples>")

        user_content_parts.append(f"<query>\n{self.user_query}\n</query>")

        full_user_content = "\n\n".join(user_content_parts)

        # Build messages in Google AI format
        messages.append({"role": "user", "content": f"{self.system_prompt}\n\n{full_user_content}"})

        return messages
