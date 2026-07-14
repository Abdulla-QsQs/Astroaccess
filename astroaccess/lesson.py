from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .paths import LESSONS_DIR, SYLLABUS_PATH


@dataclass(frozen=True)
class ContentBlock:
    heading: str
    body: str
    diagram: str | None = None


@dataclass(frozen=True)
class Lesson:
    slug: str
    title: str
    age_group: str
    reading_level: str
    summary: str
    learning_goals: list[str]
    key_words: dict[str, str]
    content_blocks: list[ContentBlock]
    diagrams: list[dict[str, Any]] = field(default_factory=list)
    source_notes: list[dict[str, str]] = field(default_factory=list)
    accessibility_notes: list[str] = field(default_factory=list)
    narration: list[str] = field(default_factory=list)


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML object.")
    return data


def list_lessons() -> list[str]:
    return sorted(path.stem for path in LESSONS_DIR.glob("*.yaml"))


def load_syllabus() -> dict[str, Any]:
    return _load_yaml(SYLLABUS_PATH)


def load_lesson(slug: str) -> Lesson:
    path = LESSONS_DIR / f"{slug}.yaml"
    if not path.exists():
        available = ", ".join(list_lessons()) or "none"
        raise FileNotFoundError(f"Lesson '{slug}' was not found. Available lessons: {available}")

    raw = _load_yaml(path)
    blocks = [
        ContentBlock(
            heading=str(block["heading"]),
            body=str(block["body"]),
            diagram=block.get("diagram"),
        )
        for block in raw.get("content_blocks", [])
    ]

    return Lesson(
        slug=str(raw["slug"]),
        title=str(raw["title"]),
        age_group=str(raw["age_group"]),
        reading_level=str(raw["reading_level"]),
        summary=str(raw["summary"]),
        learning_goals=list(raw.get("learning_goals", [])),
        key_words=dict(raw.get("key_words", {})),
        content_blocks=blocks,
        diagrams=list(raw.get("diagrams", [])),
        source_notes=list(raw.get("source_notes", [])),
        accessibility_notes=list(raw.get("accessibility_notes", [])),
        narration=list(raw.get("narration", [])),
    )

