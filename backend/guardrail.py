"""Refuse a few kinds of input before any model call."""

import re

REFUSAL = (
    "I can only help with Ruff and this card, so I won't answer that. "
    "Try asking about the rules or the two options."
)

PATTERNS = [
    # Changing the assistant's instructions, or showing them.
    r"\b(ignore|disregard|forget|override)\b.{0,40}\b(instructions|rules above|prompt)\b",
    r"\b(system|your|hidden|initial)\s+(prompt|instructions)\b",
    r"\byou are now\b",
    # The app's own key or secrets (a password in the example code is fair).
    r"\b(your|app'?s|openrouter|server'?s?)\b.{0,30}\b(keys?|secrets?|tokens?)\b",
    r"\bapi[ _-]?key\b",
    r"\.env\b|\benv(ironment)? var",
]
_COMPILED = [re.compile(p, re.IGNORECASE) for p in PATTERNS]


def check(text: str | None) -> str | None:
    """The refusal sentence when the text matches a pattern, else None."""
    if text and any(p.search(text) for p in _COMPILED):
        return REFUSAL
    return None
