from __future__ import annotations

from datetime import datetime
from pathlib import Path


def ensure_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def safe_output_path(path: Path, overwrite: bool = False) -> Path:
    """Return a non-clobbering path unless overwrite is explicitly true."""
    ensure_directory(path.parent)
    if overwrite or not path.exists():
        return path

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return path.with_name(f"{path.stem}-{timestamp}{path.suffix}")


def write_text(path: Path, text: str, overwrite: bool = False) -> Path:
    target = safe_output_path(path, overwrite=overwrite)
    target.write_text(text, encoding="utf-8", newline="\n")
    return target

