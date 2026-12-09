"""Core slug conversion logic."""

import re

_WORD_RE = re.compile(r"[A-Za-z0-9]+", re.ASCII)


def to_slug(text: str) -> str:
    # Match ASCII words before lowercasing so non-ASCII case-folding characters stay separators.
    words = _WORD_RE.findall(text)
    return "-".join(word.lower() for word in words)
