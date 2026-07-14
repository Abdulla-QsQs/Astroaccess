from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import yaml

from .lesson import Lesson
from .paths import ASSETS_DIR
from .safe_io import safe_output_path


MANIFEST_PATH = ASSETS_DIR / "source_manifest.yaml"
APPROVED_DIR = ASSETS_DIR / "approved"


def load_manifest() -> dict[str, Any]:
    with MANIFEST_PATH.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{MANIFEST_PATH} must contain a YAML object.")
    return data


def approved_assets_by_id() -> dict[str, dict[str, Any]]:
    manifest = load_manifest()
    assets = manifest.get("approved_assets", [])
    return {str(asset["id"]): dict(asset) for asset in assets}


def collect_lesson_assets(
    lesson: Lesson,
    output_dir: Path,
    overwrite: bool = False,
    copy_to_output: bool = True,
) -> list[Path]:
    assets = approved_assets_by_id()
    copied: list[Path] = []
    for diagram in lesson.diagrams:
        if diagram.get("type") != "approved_asset":
            continue
        asset_id = str(diagram["asset_id"])
        metadata = assets.get(asset_id)
        if not metadata:
            raise FileNotFoundError(f"Approved asset '{asset_id}' is missing from {MANIFEST_PATH}.")
        source = APPROVED_DIR / str(metadata["local_filename"])
        if not source.exists():
            raise FileNotFoundError(
                f"Approved asset file is missing: {source}. Download or add it before export."
            )
        if copy_to_output:
            target = safe_output_path(output_dir / source.name, overwrite=overwrite)
            shutil.copyfile(source, target)
            copied.append(target)
        else:
            copied.append(source)
    return copied
