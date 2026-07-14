from __future__ import annotations

from pathlib import Path

from astroaccess.lesson_expansions import expanded_narration_lines
from astroaccess.lesson import Lesson
from astroaccess.safe_io import write_text


def export_narration_script(lesson: Lesson, output_dir: Path, overwrite: bool = False) -> Path:
    lines = [
        f"{lesson.title}",
        "=" * len(lesson.title),
        "",
        "Narration script",
        "",
    ]
    for item in expanded_narration_lines(lesson):
        lines.append(item)
        if not item.endswith("[pause]"):
            lines.append("[pause]")
        lines.append("")

    lines.extend(
        [
            "Volunteer reminder:",
            "- Read slowly.",
            "- Point to one visual feature at a time.",
            "- Ask one question, then wait.",
            "",
        ]
    )
    return write_text(output_dir / f"{lesson.slug}-narration.txt", "\n".join(lines), overwrite=overwrite)
