from __future__ import annotations

import tomllib
import unittest
from pathlib import Path

from click.testing import CliRunner

from astroaccess import __version__
from astroaccess.cli import main
from astroaccess.lesson import list_lessons, load_lesson
from astroaccess.paths import ASSETS_DIR, CATALOG_DIR, LESSONS_DIR, SYLLABUS_PATH
from astroaccess.validate import validate_lesson


ROOT = Path(__file__).resolve().parents[1]


class AstroAccessSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runner = CliRunner(env={"ASTRO_TEXT_MODE": "1"})

    def test_version_matches_project_metadata(self) -> None:
        metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(metadata["project"]["version"], __version__)

    def test_packaged_data_is_present(self) -> None:
        self.assertTrue(SYLLABUS_PATH.is_file())
        self.assertTrue(LESSONS_DIR.is_dir())
        self.assertTrue(ASSETS_DIR.is_dir())
        self.assertTrue((CATALOG_DIR / "three_d.yaml").is_file())

    def test_every_lesson_validates(self) -> None:
        slugs = list(list_lessons())
        self.assertGreaterEqual(len(slugs), 6)
        for slug in slugs:
            with self.subTest(slug=slug):
                self.assertEqual(validate_lesson(load_lesson(slug)), [])

    def test_help_catalog_and_version_are_clean(self) -> None:
        for arguments in (["--help"], ["--version"], ["catalog"]):
            with self.subTest(arguments=arguments):
                result = self.runner.invoke(main, arguments)
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertNotIn("Traceback", result.output)

    def test_invalid_lesson_is_a_usage_error_without_traceback(self) -> None:
        result = self.runner.invoke(main, ["make", "not-a-lesson", "--pdf"])
        self.assertEqual(result.exit_code, 2)
        self.assertIn("Invalid value", result.output)
        self.assertNotIn("Traceback", result.output)

    def test_invalid_3d_object_is_a_clean_error(self) -> None:
        result = self.runner.invoke(main, ["3d", "show", "definitely-not-in-the-catalog"])
        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("Error:", result.output)
        self.assertNotIn("Traceback", result.output)

    def test_doctor_succeeds_in_an_isolated_output_folder(self) -> None:
        with self.runner.isolated_filesystem():
            result = self.runner.invoke(main, ["doctor"], env={"ASTRO_TEXT_MODE": "1"})
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("Ready", result.output)
        self.assertNotIn("FAIL", result.output)

    def test_requirements_installs_the_project(self) -> None:
        content = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        self.assertIn("-e .", content)


if __name__ == "__main__":
    unittest.main()
