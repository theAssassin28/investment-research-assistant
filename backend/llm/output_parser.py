"""Structured output extraction from LLM responses."""

import json
import re
import logging
from typing import Type, TypeVar

from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def parse_json_response(raw_text: str, schema_class: Type[T]) -> T:
    """Extract and validate JSON from an LLM response.

    Handles common LLM formatting issues:
    - Markdown code fences (```json ... ```)
    - Leading/trailing text around JSON
    - Partial JSON with missing closing braces
    - Truncated strings mid-value
    """
    # Try extracting from markdown code fences first
    cleaned = _extract_from_code_fence(raw_text)
    if cleaned:
        result = _try_parse(cleaned, schema_class)
        if result is not None:
            return result

    # Try parsing the raw text directly
    result = _try_parse(raw_text.strip(), schema_class)
    if result is not None:
        return result

    # Try finding JSON object in the text via regex
    json_match = re.search(r"\{[\s\S]*\}", raw_text)
    if json_match:
        result = _try_parse(json_match.group(), schema_class)
        if result is not None:
            return result

    # Try fixing truncated JSON (missing closing braces/brackets/strings)
    candidates = _fix_truncated_json(raw_text)
    for fixed in candidates:
        result = _try_parse(fixed, schema_class)
        if result is not None:
            return result

    raise ValueError(
        f"Failed to parse LLM response into {schema_class.__name__}. "
        f"Raw response (first 500 chars): {raw_text[:500]}"
    )


def _extract_from_code_fence(text: str) -> str | None:
    """Extract content from markdown code fences."""
    patterns = [
        r"```json\s*\n?([\s\S]*?)```",
        r"```\s*\n?([\s\S]*?)```",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).strip()
    # Also handle unclosed code fences (truncated response)
    match = re.search(r"```json\s*\n?([\s\S]*)", text)
    if match:
        return match.group(1).strip()
    return None


def _try_parse(text: str, schema_class: Type[T]) -> T | None:
    """Attempt to parse JSON text into a Pydantic model."""
    try:
        data = json.loads(text)
        return schema_class.model_validate(data)
    except (json.JSONDecodeError, ValidationError) as e:
        logger.debug(f"Parse attempt failed for {schema_class.__name__}: {e}")
        return None


def _fix_truncated_json(text: str) -> list[str]:
    """Try to fix truncated JSON by repairing strings and balancing braces.

    Returns multiple repair candidates to try.
    """
    json_match = re.search(r"\{[\s\S]*", text)
    if not json_match:
        return []

    json_text = json_match.group()
    candidates = []

    # Strategy 1: Close any unterminated string, then balance braces
    repaired = _close_unterminated_string(json_text)
    balanced = _balance_braces(repaired)
    if balanced:
        candidates.append(balanced)

    # Strategy 2: Truncate at the last successfully closed object/array element
    truncated = _truncate_at_last_complete_element(json_text)
    if truncated:
        candidates.append(truncated)

    # Strategy 3: Simple brace balancing (original approach)
    open_braces = json_text.count("{") - json_text.count("}")
    open_brackets = json_text.count("[") - json_text.count("]")
    if open_braces > 0 or open_brackets > 0:
        simple_fix = re.sub(r',\s*"[^"]*"?\s*:?\s*$', "", json_text)
        simple_fix += "]" * open_brackets + "}" * open_braces
        candidates.append(simple_fix)

    return candidates


def _close_unterminated_string(text: str) -> str:
    """If the JSON ends mid-string, close the string value."""
    # Check if we have an odd number of unescaped quotes
    in_string = False
    last_quote_pos = -1
    i = 0
    while i < len(text):
        c = text[i]
        if c == '\\' and in_string:
            i += 2  # Skip escaped character
            continue
        if c == '"':
            in_string = not in_string
            if in_string:
                last_quote_pos = i
        i += 1

    if in_string:
        # We're inside an unterminated string — close it
        # Remove any trailing partial escape sequence
        text = re.sub(r'\\$', '', text)
        text += '"'

    return text


def _balance_braces(text: str) -> str | None:
    """Balance braces and brackets, removing trailing partial elements."""
    # Remove trailing comma + whitespace before closing
    text = re.sub(r',\s*$', '', text)

    open_braces = text.count("{") - text.count("}")
    open_brackets = text.count("[") - text.count("]")

    if open_braces <= 0 and open_brackets <= 0:
        return None

    text += "]" * open_brackets + "}" * open_braces
    return text


def _truncate_at_last_complete_element(text: str) -> str | None:
    """Find the last complete JSON object in an array and truncate there."""
    # Look for the last '}, {' or '}]' pattern that would indicate
    # a complete element boundary in ticker_analyses
    # Find the last '},' which marks a complete array element
    last_complete = -1
    depth = 0
    in_string = False
    i = 0
    while i < len(text):
        c = text[i]
        if c == '\\' and in_string:
            i += 2
            continue
        if c == '"':
            in_string = not in_string
        if not in_string:
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                # Check if this closes an object at array-element depth
                if depth >= 1 and i + 1 < len(text):
                    # Look ahead for comma (next array element) or ] (end of array)
                    rest = text[i+1:].lstrip()
                    if rest and rest[0] in (',', ']'):
                        last_complete = i + 1
        i += 1

    if last_complete <= 0:
        return None

    # Truncate at the last complete element
    truncated = text[:last_complete]
    # Remove trailing comma
    truncated = truncated.rstrip().rstrip(',')
    # Balance remaining braces/brackets
    open_braces = truncated.count("{") - truncated.count("}")
    open_brackets = truncated.count("[") - truncated.count("]")
    truncated += "]" * open_brackets + "}" * open_braces
    return truncated
