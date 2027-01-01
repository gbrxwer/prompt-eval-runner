"""Tests for the prompt evaluation runner."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from evalrun.cases import Case, CaseError, load_cases
from evalrun.cli import main
from evalrun.runner import StubModel, run_case, run_suite, save_results
from evalrun.scoring import contains, exact, exact_normalized, get_scorer, prefix

CASE_FILE = """
[greet]
prompt = Say hello
expected = hello
stub = hello
tags = smoke, tone

[json_mode]
prompt = Return ok
expected = {"ok": true}
stub = {"ok":true}
"""


class CaseFileTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def write(self, text=CASE_FILE):
        path = self.root / "cases.ini"
        path.write_text(text, encoding="utf-8")
        return path

    def test_loads_sections_in_order(self):
        cases = load_cases(self.write())
        self.assertEqual([case.name for case in cases], ["greet", "json_mode"])
        self.assertEqual(cases[0].tags, ("smoke", "tone"))

    def test_missing_expected_is_rejected(self):
        with self.assertRaises(CaseError):
            load_cases(self.write("[bad]\nprompt = hi\n"))

    def test_empty_file_is_rejected(self):
        with self.assertRaises(CaseError):
            load_cases(self.write(""))


class ScoringTest(unittest.TestCase):
    def test_exact_is_strict(self):
        self.assertTrue(exact("hello", "hello"))
        self.assertFalse(exact("hello\n", "hello"))

    def test_normalized_ignores_spacing_and_case(self):
        self.assertTrue(exact_normalized("  Hello \n", "hello"))

    def test_contains_matches_inside_reply(self):
        self.assertTrue(contains("the answer is hello", "hello"))
        self.assertFalse(contains("nothing here", "hello"))

    def test_prefix_matches_reply_start(self):
        self.assertTrue(prefix("hello there", "hello"))
        self.assertFalse(prefix("well hello", "hello"))

    def test_unknown_scorer_mentions_choices(self):
        with self.assertRaises(ValueError) as ctx:
            get_scorer("fuzzy")
        self.assertIn("exact", str(ctx.exception))


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.case = Case(name="greet", prompt="Say hello", expected="hello", stub="hello")

    def test_run_case_passes_with_stub(self):
        result = run_case(self.case, StubModel(), exact)
        self.assertTrue(result.passed)
        self.assertEqual(result.actual, "hello")

    def test_stub_is_deterministic(self):
        model = StubModel()
        prompt_case = Case(name="free", prompt="anything", expected="stub")
        self.assertEqual(model.respond(prompt_case), model.respond(prompt_case))

    def test_fail_fast_stops_after_failure(self):
        failing = Case(name="bad", prompt="x", expected="hello", stub="bye")
        results = run_suite([failing, self.case], StubModel(), exact, fail_fast=True)
        self.assertEqual(len(results), 1)


class StorageTest(unittest.TestCase):
    def test_save_results_writes_run_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "runs.sqlite"
            case = Case(name="greet", prompt="hi", expected="hello", stub="hello")
            save_results(db, [run_case(case, StubModel(), exact)],
                         source="cases.ini", scorer="exact")
            with sqlite3.connect(db) as conn:
                passed, failed = conn.execute("select passed, failed from runs").fetchone()
                names = [row[0] for row in conn.execute("select case_name from results")]
        self.assertEqual((passed, failed), (1, 0))
        self.assertEqual(names, ["greet"])


class CliTest(unittest.TestCase):
    def run_cli(self, body, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cases.ini"
            path.write_text(body, encoding="utf-8")
            return main([str(path), *extra])

    def test_success_exit_code(self):
        body = "[greet]\nprompt = hi\nexpected = hello\nstub = hello\n"
        self.assertEqual(self.run_cli(body), 0)

    def test_failure_exit_code(self):
        body = "[greet]\nprompt = hi\nexpected = hello\nstub = bye\n"
        self.assertEqual(self.run_cli(body, "--scorer", "exact"), 1)
