"""Parse prompt evaluation cases from an INI file."""
from __future__ import annotations

import configparser
from dataclasses import dataclass, field
from pathlib import Path


class CaseError(ValueError):
    """Raised when a case file is missing or malformed."""


@dataclass(frozen=True)
class Case:
    name: str
    prompt: str
    expected: str
    tags: tuple[str, ...] = ()
    stub: str = ""
    metadata: dict[str, str] = field(default_factory=dict)


def _split_tags(raw: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in raw.split(",") if part.strip())


def load_cases(path: str | Path) -> list[Case]:
    source = Path(path)
    if not source.is_file():
        raise CaseError(f"case file not found: {source}")
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    try:
        parser.read_string(source.read_text(encoding="utf-8"))
    except configparser.Error as exc:
        raise CaseError(f"invalid ini syntax: {exc}") from exc
    cases: list[Case] = []
    for section in parser.sections():
        block = parser[section]
        prompt = block.get("prompt", "").strip()
        expected = block.get("expected", "").strip()
        if not prompt:
            raise CaseError(f"case {section!r} has no prompt")
        if not expected:
            raise CaseError(f"case {section!r} has no expected value")
        extras = {key: value for key, value in block.items()
                  if key not in {"prompt", "expected", "tags", "stub"}}
        cases.append(Case(name=section, prompt=prompt, expected=expected,
                          tags=_split_tags(block.get("tags", "")),
                          stub=block.get("stub", "").strip(),
                          metadata=extras))
    if not cases:
        raise CaseError("no cases defined")
    return cases
