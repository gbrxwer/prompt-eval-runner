"""Execute prompt cases against a deterministic local stub."""
from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from .cases import Case
from .scoring import Scorer

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    scorer TEXT NOT NULL,
    passed INTEGER NOT NULL,
    failed INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS results (
    run_id INTEGER NOT NULL REFERENCES runs(id),
    case_name TEXT NOT NULL,
    passed INTEGER NOT NULL,
    expected TEXT NOT NULL,
    actual TEXT NOT NULL
);
"""


@dataclass(frozen=True)
class Result:
    case: str
    passed: bool
    expected: str
    actual: str


class StubModel:
    """Deterministic stand-in for a hosted model endpoint."""

    def __init__(self, responses: dict[str, str] | None = None) -> None:
        self._responses = dict(responses or {})

    def respond(self, case: Case) -> str:
        if case.stub:
            return case.stub
        if case.name in self._responses:
            return self._responses[case.name]
        digest = hashlib.sha256(case.prompt.encode("utf-8")).hexdigest()
        return f"stub-{digest[:8]}"


def run_case(case: Case, model: StubModel, scorer: Scorer) -> Result:
    actual = model.respond(case)
    return Result(case=case.name, passed=scorer(actual, case.expected),
                  expected=case.expected, actual=actual)


def run_suite(cases: list[Case], model: StubModel, scorer: Scorer,
              fail_fast: bool = False) -> list[Result]:
    results: list[Result] = []
    for case in cases:
        result = run_case(case, model, scorer)
        results.append(result)
        if fail_fast and not result.passed:
            break
    return results


def save_results(path: str | Path, results: list[Result], source: str,
                 scorer: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    passed = sum(1 for item in results if item.passed)
    with sqlite3.connect(target) as conn:
        conn.executescript(SCHEMA)
        cursor = conn.execute(
            "INSERT INTO runs (source, scorer, passed, failed) VALUES (?, ?, ?, ?)",
            (source, scorer, passed, len(results) - passed),
        )
        run_id = cursor.lastrowid
        conn.executemany(
            "INSERT INTO results (run_id, case_name, passed, expected, actual) VALUES (?, ?, ?, ?, ?)",
            [(run_id, item.case, int(item.passed), item.expected, item.actual)
             for item in results],
        )
