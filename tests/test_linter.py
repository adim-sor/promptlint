"""Tests for the promptlint rules and command line entry point."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from promptlint.cli import main
from promptlint.linter import lint_file, lint_prompt
from promptlint.model import LintConfig, PromptFile, estimate_tokens


def make_prompt(text: str, name: str = "prompt.md") -> PromptFile:
    return PromptFile(path=Path(name), lines=text.splitlines())


CLEAN = "# Task\n\nSummarise the ticket.\n\n## Rules\nStay under 120 words.\n"
EMPTY = "# Task\n\n## Examples\n\n## Rules\nStay short.\n"


class RuleTest(unittest.TestCase):
    def test_clean_prompt_has_no_findings(self):
        self.assertEqual(lint_prompt(make_prompt(CLEAN)), [])

    def test_empty_section_is_reported(self):
        rules = [finding.rule for finding in lint_prompt(make_prompt(EMPTY))]
        self.assertIn("empty-section", rules)

    def test_missing_title_is_reported(self):
        rules = [finding.rule for finding in lint_prompt(make_prompt("## Only\nbody\n"))]
        self.assertIn("missing-title", rules)

    def test_long_line_respects_limit(self):
        prompt = make_prompt("# T\n\n" + "x" * 40 + "\n")
        config = LintConfig(max_line_length=20)
        rules = [finding.rule for finding in lint_prompt(prompt, config)]
        self.assertEqual(rules, ["long-line"])

    def test_token_budget_is_reported(self):
        prompt = make_prompt("# T\n\none two three four five\n")
        rules = [finding.rule for finding in lint_prompt(prompt, LintConfig(max_tokens=3))]
        self.assertIn("token-budget", rules)

    def test_estimate_tokens_counts_words(self):
        self.assertEqual(estimate_tokens("alpha beta gamma"), 3)


class CliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def write(self, name: str, text: str) -> Path:
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(argv)
        return code, buffer.getvalue()

    def test_clean_file_exits_zero(self):
        path = self.write("clean.md", CLEAN)
        code, output = self.run_cli([str(path)])
        self.assertEqual(code, 0)
        self.assertIn("checked 1 file(s), 0 finding(s)", output)

    def test_findings_exit_one(self):
        path = self.write("empty.md", EMPTY)
        code, _ = self.run_cli([str(path), "--quiet"])
        self.assertEqual(code, 1)

    def test_json_output_parses(self):
        path = self.write("empty.md", EMPTY)
        code, output = self.run_cli([str(path), "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(output)
        self.assertEqual(payload[0]["rule"], "empty-section")

    def test_directory_scan_finds_markdown(self):
        self.write("a.md", CLEAN)
        self.write("notes.txt", "ignored\n")
        code, output = self.run_cli([str(self.dir)])
        self.assertEqual(code, 0)
        self.assertIn("checked 1 file(s)", output)

    def test_missing_file_exits_two(self):
        code, _ = self.run_cli([str(self.dir / "nope.md")])
        self.assertEqual(code, 2)

    def test_zero_budget_exits_two(self):
        path = self.write("clean.md", CLEAN)
        code, _ = self.run_cli([str(path), "--max-tokens", "0"])
        self.assertEqual(code, 2)

    def test_lint_file_helper(self):
        path = self.write("empty.md", EMPTY)
        self.assertTrue(lint_file(path))
