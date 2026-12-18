"""Tests for bump-version.py. Run: python3 scripts/test_bump_version.py"""
import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("bump_version", Path(__file__).with_name("bump-version.py"))
bump = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bump)


class RenderTest(unittest.TestCase):
    def test_a_table_between_items_keeps_blank_lines_around_it(self):
        # Without the blank line before it, markdown reads the table as text of the item above.
        body = "\n".join([
            "### Changed",
            "",
            "- first item",
            "",
            "| a | b |",
            "|---|---|",
            "| 1 | 2 |",
            "",
            "- second item",
        ])
        out = bump.render("## [1.0.0] - 2026-12-18", bump.parse_sections(body))
        self.assertIn("- first item\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n- second item\n", out)

    def test_items_without_a_table_stay_one_per_line(self):
        out = bump.render("## [1.0.0] - 2026-12-18", bump.parse_sections("### Added\n\n- a\n- b\n  - nested"))
        self.assertEqual(out, "## [1.0.0] - 2026-12-18\n\n### Added\n\n- a\n- b\n  - nested\n\n")


if __name__ == "__main__":
    unittest.main()
