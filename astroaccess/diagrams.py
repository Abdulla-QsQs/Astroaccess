from __future__ import annotations

from html import escape
from math import cos, pi, sin
from pathlib import Path

from .lesson import Lesson
from .safe_io import safe_output_path


SVG_HEADER = '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="780" viewBox="0 0 1200 780" role="img">'


def _moon_phase_svg() -> str:
    labels = [
        ("New Moon", 0.0, 700, 172, "The Moon is between Earth and Sun."),
        ("Waxing Crescent", 0.125, 1012, 280, "A small bright curve appears."),
        ("First Quarter", 0.25, 1048, 468, "Half of the Moon looks bright."),
        ("Waxing Gibbous", 0.375, 952, 646, "More than half looks bright."),
        ("Full Moon", 0.5, 600, 724, "The whole near side looks bright."),
        ("Waning Gibbous", 0.625, 248, 646, "The bright part starts shrinking."),
        ("Last Quarter", 0.75, 152, 468, "Half looks bright again."),
        ("Waning Crescent", 0.875, 188, 280, "Only a small bright curve remains."),
    ]
    cx, cy = 600, 430
    orbit_r = 230
    pieces = [
        SVG_HEADER,
        "<title>Moon phases diagram</title>",
        "<desc>High contrast diagram showing eight Moon phases around Earth, with sunlight coming from the right.</desc>",
        '<rect width="1200" height="780" fill="#07111f"/>',
        '<text x="56" y="66" fill="#ffffff" font-size="38" font-family="Arial" font-weight="700">Moon Phases</text>',
        '<text x="56" y="106" fill="#d7e7ff" font-size="23" font-family="Arial">Sunlight comes from the right. Labels are placed outside the orbit for clear reading.</text>',
        f'<circle cx="{cx}" cy="{cy}" r="{orbit_r}" fill="none" stroke="#8fb7ff" stroke-width="4" stroke-dasharray="12 12"/>',
        f'<circle cx="{cx}" cy="{cy}" r="58" fill="#2e8cff" stroke="#ffffff" stroke-width="5"/>',
        f'<text x="{cx}" y="{cy + 8}" text-anchor="middle" fill="#ffffff" font-size="26" font-family="Arial" font-weight="700">Earth</text>',
        '<line x1="1130" y1="430" x2="1000" y2="430" stroke="#ffd45a" stroke-width="10" marker-end="url(#arrow)"/>',
        '<text x="1040" y="385" text-anchor="middle" fill="#ffe08a" font-size="26" font-family="Arial" font-weight="700">Sunlight</text>',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L9,3 z" fill="#ffd45a"/></marker></defs>',
    ]

    for label, phase, label_x, label_y, alt in labels:
        angle = -pi / 2 + phase * 2 * pi
        x = cx + orbit_r * cos(angle)
        y = cy + orbit_r * sin(angle)
        pieces.extend(
            [
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="42" fill="#111827" stroke="#ffffff" stroke-width="3"/>',
                _phase_shape(x, y, phase),
                f'<rect x="{label_x - 96}" y="{label_y - 28}" width="192" height="42" rx="10" fill="#07111f" stroke="#31435f" stroke-width="2"/>',
                f'<text x="{label_x}" y="{label_y}" text-anchor="middle" fill="#ffffff" font-size="19" font-family="Arial" font-weight="700">{escape(label)}</text>',
                f'<desc>{escape(alt)}</desc>',
            ]
        )

    pieces.append("</svg>")
    return "\n".join(pieces)


def _phase_shape(x: float, y: float, phase: float) -> str:
    if phase == 0.0:
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="34" fill="#1f2937"/>'
    if phase == 0.5:
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="34" fill="#f8fafc"/>'
    if phase in (0.25, 0.75):
        bright_side = "right" if phase == 0.25 else "left"
        if bright_side == "right":
            return f'<path d="M{x:.1f},{y-34:.1f} A34,34 0 0,1 {x:.1f},{y+34:.1f} Z" fill="#f8fafc"/>'
        return f'<path d="M{x:.1f},{y-34:.1f} A34,34 0 0,0 {x:.1f},{y+34:.1f} Z" fill="#f8fafc"/>'
    crescent = phase in (0.125, 0.875)
    if phase < 0.5:
        width = 18 if crescent else 52
        return f'<ellipse cx="{x+8:.1f}" cy="{y:.1f}" rx="{width/2:.1f}" ry="34" fill="#f8fafc"/>'
    width = 52 if not crescent else 18
    return f'<ellipse cx="{x-8:.1f}" cy="{y:.1f}" rx="{width/2:.1f}" ry="34" fill="#f8fafc"/>'


def generate_diagrams(lesson: Lesson, output_dir: Path, overwrite: bool = False) -> list[Path]:
    generated: list[Path] = []
    for diagram in lesson.diagrams:
        diagram_id = diagram.get("id")
        if diagram_id == "moon_phases_cycle_high_contrast":
            target = safe_output_path(output_dir / f"{lesson.slug}-moon-phases-high-contrast.svg", overwrite=overwrite)
            target.write_text(_moon_phase_svg(), encoding="utf-8", newline="\n")
            generated.append(target)
    return generated
