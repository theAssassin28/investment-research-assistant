"""Token budget management using word-count heuristics."""


def estimate_tokens(text: str) -> int:
    """Estimate token count from text using word-count heuristic.

    Approximation: tokens ~= words * 1.3
    """
    if not text:
        return 0
    word_count = len(text.split())
    return int(word_count * 1.3)


def truncate_to_budget(text: str, max_tokens: int) -> str:
    """Truncate text to fit within a token budget.

    Cuts at word boundaries to avoid splitting words.
    """
    if not text or max_tokens <= 0:
        return ""
    current_tokens = estimate_tokens(text)
    if current_tokens <= max_tokens:
        return text

    # Estimate max words from token budget
    max_words = int(max_tokens / 1.3)
    words = text.split()
    if max_words <= 0:
        return ""
    truncated = " ".join(words[:max_words])
    return truncated + " [truncated]"


def fits_budget(text: str, max_tokens: int) -> bool:
    """Check if text fits within a token budget."""
    return estimate_tokens(text) <= max_tokens
