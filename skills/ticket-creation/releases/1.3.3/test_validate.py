"""Small dependency-free regression suite."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from validate import main, validate


BASE = {"title": "Fix cleanup", "problem": "Stale folders remain", "change needed": "Remove safe disposable folders", "done when": "Completed folders are removed without loss"}


class ValidatorTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate([BASE]), [])

    def test_distinct(self):
        self.assertEqual(validate([BASE, dict(BASE, title="Show version", problem="Version unknown", **{"change needed": "Display SHA", "done when": "Running SHA visible"})]), [])

    def test_bad_collection(self):
        for value in ([], {}, None, "ticket", [None], ["ticket"]):
            with self.subTest(value=value):
                self.assertTrue(validate(value))

    def test_missing(self):
        self.assertTrue(validate([{k: v for k, v in BASE.items() if k != "problem"}]))

    def test_extra(self):
        self.assertTrue(validate([dict(BASE, priority="high")]))

    def test_invalid_values(self):
        for value in (None, 1, True, [], {}, "", " \n "):
            with self.subTest(value=value):
                self.assertTrue(validate([dict(BASE, problem=value)]))

    def test_placeholder(self):
        for value in ("TBD", "[TODO]", "...", "—", "N/A", "To be determined", "<placeholder>"):
            with self.subTest(value=value):
                for field in BASE:
                    self.assertTrue(validate([dict(BASE, **{field: value})]))

    def test_not_placeholder(self):
        self.assertEqual(validate([dict(BASE, problem="TODO entries are not displayed")]), [])

    def test_duplicate_title(self):
        self.assertTrue(any("duplicate title" in e for e in validate([BASE, dict(BASE, title=" FIX   CLEANUP ", problem="Different problem")])))

    def test_unicode_normalization(self):
        self.assertTrue(any("duplicate title" in e for e in validate([BASE, dict(BASE, title="Ｆｉｘ cleanup")])))

    def test_duplicate_requirements(self):
        self.assertTrue(any("identical normalized requirements" in e for e in validate([BASE, dict(BASE, title="Repair cleanup", problem=" STALE   FOLDERS REMAIN ")])))

    def test_shared_criteria_distinct_scope(self):
        self.assertEqual(validate([BASE, dict(BASE, title="Cleanup other app", problem="Other app stale folders remain")]), [])

    def run_cli(self, payload):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tickets.json"
            path.write_text(payload, encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([str(path)])
            return code, output.getvalue()

    def test_cli_success(self):
        code, output = self.run_cli(json.dumps([BASE]))
        self.assertEqual(code, 0)
        self.assertIn("structure only", output)

    def test_cli_duplicate_key(self):
        code, output = self.run_cli('[{"title":"first",' + json.dumps(BASE)[1:] + ']')
        self.assertEqual(code, 1)
        self.assertIn("Duplicate JSON key", output)

    def test_cli_malformed(self):
        self.assertEqual(self.run_cli("[{")[0], 1)

    def test_cli_bom(self):
        self.assertEqual(self.run_cli("\ufeff" + json.dumps([BASE]))[0], 0)

    def test_cli_usage(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main([]), 1)
            self.assertEqual(main(["a", "b"]), 1)
            self.assertEqual(main(["/nonexistent/quick-ticket-test.json"]), 1)


if __name__ == "__main__":
    unittest.main()
