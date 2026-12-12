"""Scoring functions that compare stub output with expected text."""
from __future__ import annotations

import re
import unicodedata
from typing import Callable

Scorer = Callable[[str, str], bool]


def _normalize(text: str) -> str:
    collapsed = re.sub(r"\s+", " ", text.strip())
    return unicodedata.normalize("NFKC", collapsed).casefold()


def exact(actual: str, expected: str) -> bool:
    """Byte-for-byte comparison, useful for strict JSON or code output."""
    return actual == expected


def exact_normalized(actual: str, expected: str) -> bool:
    """Compare after trimming, collapsing whitespace, and case folding."""
    return _normalize(actual) == _normalize(expected)


def contains(actual: str, expected: str) -> bool:
    """Pass when the expected text appears anywhere in the reply."""
    return _normalize(expected) in _normalize(actual)


def prefix(actual: str, expected: str) -> bool:
    """Pass when the reply starts with the expected text."""
    return _normalize(actual).startswith(_normalize(expected))


SCORERS: dict[str, Scorer] = {
    "exact": exact,
    "exact-normalized": exact_normalized,
    "contains": contains,
    "prefix": prefix,
}


def get_scorer(name: str) -> Scorer:
    try:
        return SCORERS[name]
    except KeyError as exc:
        known = ", ".join(sorted(SCORERS))
        raise ValueError(f"unknown scorer {name!r}; choose one of: {known}") from exc
