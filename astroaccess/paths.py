from __future__ import annotations

from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent
DATA_DIR = PACKAGE_ROOT / "data"
SYLLABUS_PATH = DATA_DIR / "syllabus.yaml"
LESSONS_DIR = DATA_DIR / "lessons"
ASSETS_DIR = DATA_DIR / "assets"
CATALOG_DIR = DATA_DIR / "catalog"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"
