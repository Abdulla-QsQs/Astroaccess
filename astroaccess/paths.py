from __future__ import annotations

import os
from pathlib import Path


PACKAGE_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_ROOT.parent
DATA_DIR = PACKAGE_ROOT / "data"
SYLLABUS_PATH = DATA_DIR / "syllabus.yaml"
LESSONS_DIR = DATA_DIR / "lessons"
ASSETS_DIR = DATA_DIR / "assets"
CATALOG_DIR = DATA_DIR / "catalog"


def _output_directory() -> Path:
    """Return a writable output folder independent of the install location."""
    configured = os.environ.get("ASTROACCESS_OUTPUT_DIR", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return (Path.cwd() / "outputs").resolve()


OUTPUTS_DIR = _output_directory()
