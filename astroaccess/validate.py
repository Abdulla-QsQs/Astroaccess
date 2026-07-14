from __future__ import annotations

from .lesson import Lesson


MAX_SENTENCE_WORDS = 22
REQUIRED_SOURCE_KEYS = {"title", "url", "license", "attribution"}


def _sentence_word_counts(text: str) -> list[int]:
    pieces = []
    current = []
    for token in text.replace("\n", " ").split():
        current.append(token)
        if token.endswith((".", "!", "?")):
            pieces.append(len(current))
            current = []
    if current:
        pieces.append(len(current))
    return pieces


def validate_lesson(lesson: Lesson) -> list[str]:
    issues: list[str] = []

    if not lesson.learning_goals:
        issues.append("Lesson has no learning goals.")
    if not lesson.content_blocks:
        issues.append("Lesson has no content blocks.")
    if not lesson.source_notes:
        issues.append("Lesson has no source notes.")

    for index, block in enumerate(lesson.content_blocks, start=1):
        if not block.heading.strip():
            issues.append(f"Content block {index} has an empty heading.")
        if not block.body.strip():
            issues.append(f"Content block {index} has an empty body.")
        long_counts = [count for count in _sentence_word_counts(block.body) if count > MAX_SENTENCE_WORDS]
        if long_counts:
            issues.append(
                f"Content block {index} has long sentence(s): {', '.join(map(str, long_counts))} words."
            )

    for index, source in enumerate(lesson.source_notes, start=1):
        missing = REQUIRED_SOURCE_KEYS - set(source)
        if missing:
            issues.append(f"Source note {index} is missing: {', '.join(sorted(missing))}.")

    return issues

