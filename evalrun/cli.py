"""Command line entry point for the prompt evaluation runner."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from .cases import CaseError, load_cases
from .runner import StubModel, run_suite, save_results
from .scoring import SCORERS, get_scorer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evalrun",
        description="Run prompt cases against a local stub model and score the replies.",
    )
    parser.add_argument("cases", help="INI file containing prompt cases")
    parser.add_argument("--scorer", default="exact", choices=sorted(SCORERS),
                        help="comparison used to grade each reply (default: exact)")
    parser.add_argument("--db", help="record the run in this sqlite database")
    parser.add_argument("--json", action="store_true", help="print results as JSON")
    parser.add_argument("--fail-fast", action="store_true", help="stop at the first failure")
    parser.add_argument("--list-scorers", action="store_true",
                        help="print scorer names and exit")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.list_scorers:
        print("\n".join(sorted(SCORERS)))
        return 0
    try:
        cases = load_cases(args.cases)
    except CaseError as exc:
        print(f"evalrun: {exc}", file=sys.stderr)
        return 2
    results = run_suite(cases, StubModel(), get_scorer(args.scorer),
                        fail_fast=args.fail_fast)
    if args.db:
        save_results(args.db, results, source=args.cases, scorer=args.scorer)
    if args.json:
        print(json.dumps([asdict(item) for item in results], indent=2))
    else:
        for item in results:
            status = "PASS" if item.passed else "FAIL"
            print(f"{status} {item.case} expected={item.expected!r} actual={item.actual!r}")
        passed = sum(1 for item in results if item.passed)
        print(f"\n{passed} passed, {len(results) - passed} failed")
    return 0 if all(item.passed for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
