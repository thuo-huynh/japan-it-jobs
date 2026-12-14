"""Map each source's Japanese-language wording to one JLPT-style scale."""

from __future__ import annotations

import re

from crawler.models import JapaneseLevel

_RULES: list[tuple[re.Pattern[str], JapaneseLevel]] = [
    # "No Japanese required" must win over "Japanese" appearing anywhere.
    (re.compile(r"no\s+japanese|japanese\s*:?\s*(is\s+)?not\s+required|japanese\s*:\s*none|日本語不要", re.I), "none"),
    (re.compile(r"\bN1\b|native(\s+level)?\s+japanese|japanese\s*[:(]?\s*native|fluent\s+japanese|japanese\s*[:(]?\s*fluent", re.I), "N1"),
    (re.compile(r"\bN2\b|business(\s+level)?\s+japanese|japanese\s*[:(]?\s*business|japanese\s+required", re.I), "N2"),
    (re.compile(r"\bN3\b|conversational\s+japanese|japanese\s*[:(]?\s*conversational|daily\s+conversation", re.I), "N3"),
    (re.compile(r"\bN[45]\b|basic\s+japanese|japanese\s*[:(]?\s*basic|beginner", re.I), "basic"),
]


def parse_japanese(*texts: str | None) -> JapaneseLevel:
    """Check the most specific text first (the source's own label), then the rest."""
    for text in texts:
        if not text:
            continue
        for pattern, level in _RULES:
            if pattern.search(text):
                return level
    return "unknown"


RANK: dict[JapaneseLevel, int] = {"none": 0, "basic": 1, "N3": 2, "N2": 3, "N1": 4, "unknown": 5}
