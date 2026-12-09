"""Core slug conversion logic."""

import re

_WORD_RE = re.compile(r"[A-Za-z0-9]+", re.ASCII)


def to_slug(text: str, max_len: int | None = None) -> str:
    """Convert text to a lowercase ASCII slug, optionally truncated to max_len."""
    if max_len is not None and (
        isinstance(max_len, bool) or not isinstance(max_len, int) or max_len < 1
    ):
        raise ValueError("max_len must be an integer >= 1")
    # Match ASCII words before lowercasing so non-ASCII letters stay separators.
    words = _WORD_RE.findall(text)
    slug = "-".join(word.lower() for word in words)
    if max_len is not None:
        return slug[:max_len].rstrip("-")
    return slug
