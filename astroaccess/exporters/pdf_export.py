from __future__ import annotations

import math
import re
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

from astroaccess.lesson import Lesson
from astroaccess.lesson_expansions import ASTRO_TOPIC_LIBRARY, get_lesson_expansion
from astroaccess.paths import ASSETS_DIR
from astroaccess.safe_io import safe_output_path


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
PORTRAIT = letter
SPREAD = landscape(letter)

FONT_REGULAR = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FONT_ITALIC = "Helvetica-Oblique"

PHOTO_BLACKLIST = {
    # These API hits are technically NASA catalog items, but they look like
    # posters/team photos/plots instead of clean astronomy-book visuals.
    "nasa-catalog-mars.jpg",
    "nasa-catalog-space-station.jpg",
}

LESSON_REVIEW_ANSWERS: dict[str, list[str]] = {
    "our-place-in-space": [
        "Our home planet is Earth.",
        "The Sun is at the center of the Solar System.",
        "The Moon moves around Earth.",
        "Solar System drawings are usually not to scale because the real distances are too large for one page.",
    ],
    "gravity": [
        "Gravity pulls objects together.",
        "Objects fall toward Earth because Earth's gravity pulls them downward.",
        "Yes. Gravity works in space and helps make orbits.",
        "Gravity pulls the Moon toward Earth while the Moon keeps moving forward, so the Moon follows a curved orbit.",
    ],
    "moon-phases": [
        "No. The Moon reflects sunlight.",
        "Waxing means the bright part of the Moon looks like it is growing.",
        "The Full Moon looks fully bright from Earth.",
        "The Moon looks different because we see different amounts of its sunlit half as it moves around Earth.",
    ],
    "orbits": [
        "An orbit is the path one object follows around another object.",
        "Earth orbits the Sun.",
        "The Moon orbits Earth.",
        "Gravity matters because it pulls orbiting objects inward while they keep moving forward.",
    ],
    "stars": [
        "The closest star to Earth is the Sun.",
        "Yes. Stars make their own light.",
        "Faraway stars look small because they are very far from Earth.",
        "Star color can help scientists study a star's surface temperature and properties.",
    ],
    "galaxies-and-deep-space": [
        "A galaxy is a huge group of stars, gas, dust, and dark matter held together by gravity.",
        "Our home galaxy is the Milky Way.",
        "The Sun is inside the Milky Way, in our local part of the galaxy.",
        "One galaxy shape is spiral. Other examples are elliptical and irregular.",
    ],
}


def _register_fonts() -> None:
    global FONT_REGULAR, FONT_BOLD, FONT_ITALIC
    candidates = [
        ("AstroRegular", Path("C:/Windows/Fonts/arial.ttf")),
        ("AstroBold", Path("C:/Windows/Fonts/arialbd.ttf")),
        ("AstroItalic", Path("C:/Windows/Fonts/ariali.ttf")),
    ]
    try:
        for name, path in candidates:
            if path.exists() and name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, str(path)))
        if {"AstroRegular", "AstroBold", "AstroItalic"}.issubset(set(pdfmetrics.getRegisteredFontNames())):
            FONT_REGULAR = "AstroRegular"
            FONT_BOLD = "AstroBold"
            FONT_ITALIC = "AstroItalic"
    except Exception:
        FONT_REGULAR = "Helvetica"
        FONT_BOLD = "Helvetica-Bold"
        FONT_ITALIC = "Helvetica-Oblique"


def _clean_text(text: str) -> str:
    text = str(text)
    replacements = {
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
        "\ufffd": "'",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return re.sub(r"\s+", " ", text).strip()


def _style(
    name: str,
    size: float,
    leading: float,
    color: str = "#111827",
    *,
    font: str | None = None,
    alignment: int = TA_LEFT,
    space_after: float = 0,
) -> ParagraphStyle:
    return ParagraphStyle(
        name=name,
        fontName=font or FONT_REGULAR,
        fontSize=size,
        leading=leading,
        textColor=colors.HexColor(color),
        alignment=alignment,
        spaceAfter=space_after,
    )


def _para(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(_clean_text(text)), style)


def _rich(markup: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(_clean_text(markup), style)


def _draw_para(canvas: Canvas, text: str, style: ParagraphStyle, x: float, top: float, width: float) -> float:
    paragraph = _para(text, style)
    _, height = paragraph.wrap(width, 10 * inch)
    paragraph.drawOn(canvas, x, top - height)
    return top - height


def _draw_rich(canvas: Canvas, markup: str, style: ParagraphStyle, x: float, top: float, width: float) -> float:
    paragraph = _rich(markup, style)
    _, height = paragraph.wrap(width, 10 * inch)
    paragraph.drawOn(canvas, x, top - height)
    return top - height


def _fit_text(canvas: Canvas, paragraphs: list[str], x: float, top: float, width: float, max_height: float, style: ParagraphStyle) -> float:
    font_size = style.fontSize
    leading = style.leading
    while font_size >= 7.4:
        trial = _style(
            style.name + "Fit",
            font_size,
            max(font_size + 2.2, leading - (style.fontSize - font_size) * 0.9),
            _color_hex(style.textColor),
            font=style.fontName,
            alignment=style.alignment,
        )
        heights = []
        for text in paragraphs:
            p = _para(text, trial)
            _, h = p.wrap(width, 10 * inch)
            heights.append(h + 7)
        if sum(heights) <= max_height:
            y = top
            for text in paragraphs:
                y = _draw_para(canvas, text, trial, x, y, width) - 7
            return y
        font_size -= 0.4
    y = top
    for text in paragraphs[:3]:
        y = _draw_para(canvas, text, style, x, y, width) - 5
    return y


def _color_hex(color_obj: object) -> str:
    try:
        r, g, b = color_obj.red, color_obj.green, color_obj.blue
        return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"
    except Exception:
        return "#111827"


def _image_size(path: Path) -> tuple[int, int]:
    with PILImage.open(path) as image:
        return image.size


def _draw_image_cover(canvas: Canvas, path: Path, x: float, y: float, width: float, height: float) -> None:
    try:
        image_width, image_height = _image_size(path)
        scale = max(width / image_width, height / image_height)
        draw_width = image_width * scale
        draw_height = image_height * scale
        canvas.drawImage(
            str(path),
            x + (width - draw_width) / 2,
            y + (height - draw_height) / 2,
            draw_width,
            draw_height,
            preserveAspectRatio=True,
            mask="auto",
        )
    except Exception:
        canvas.setFillColor(colors.HexColor("#030712"))
        canvas.rect(x, y, width, height, fill=1, stroke=0)


def _draw_image_contain(canvas: Canvas, path: Path, x: float, y: float, width: float, height: float) -> None:
    try:
        image_width, image_height = _image_size(path)
        scale = min(width / image_width, height / image_height)
        draw_width = image_width * scale
        draw_height = image_height * scale
        canvas.drawImage(
            str(path),
            x + (width - draw_width) / 2,
            y + (height - draw_height) / 2,
            draw_width,
            draw_height,
            preserveAspectRatio=True,
            mask="auto",
        )
    except Exception:
        canvas.setFillColor(colors.HexColor("#111827"))
        canvas.roundRect(x, y, width, height, 12, fill=1, stroke=0)


def _draw_image_cover_clipped(canvas: Canvas, path: Path, x: float, y: float, width: float, height: float) -> None:
    canvas.saveState()
    clip = canvas.beginPath()
    clip.rect(x, y, width, height)
    canvas.clipPath(clip, stroke=0, fill=0)
    _draw_image_cover(canvas, path, x, y, width, height)
    canvas.restoreState()


def _overlay(canvas: Canvas, x: float, y: float, width: float, height: float, color: str, alpha: float) -> None:
    canvas.saveState()
    if hasattr(canvas, "setFillAlpha"):
        canvas.setFillAlpha(alpha)
    canvas.setFillColor(colors.HexColor(color))
    canvas.rect(x, y, width, height, fill=1, stroke=0)
    canvas.restoreState()


def _solid_rect(canvas: Canvas, x: float, y: float, width: float, height: float, color: str) -> None:
    canvas.setFillColor(colors.HexColor(color))
    canvas.rect(x, y, width, height, fill=1, stroke=0)


def _round_overlay(canvas: Canvas, x: float, y: float, width: float, height: float, color: str, alpha: float, radius: float = 14) -> None:
    canvas.saveState()
    if hasattr(canvas, "setFillAlpha"):
        canvas.setFillAlpha(alpha)
    canvas.setFillColor(colors.HexColor(color))
    canvas.roundRect(x, y, width, height, radius, fill=1, stroke=0)
    canvas.restoreState()


def _draw_title(canvas: Canvas, title: str, x: float, y: float, width: float, size: float, color: str = "#ffffff") -> float:
    style = _style("PageTitle", size, size * 1.08, color, font=FONT_BOLD)
    return _draw_para(canvas, title, style, x, y, width)


def _footer(canvas: Canvas, page: int, lesson: Lesson, width: float, light: bool = True) -> None:
    color = "#ffffff" if light else "#334155"
    canvas.saveState()
    canvas.setFillColor(colors.HexColor(color))
    canvas.setFont(FONT_REGULAR, 8.5)
    canvas.drawString(0.34 * inch, 0.22 * inch, "AstroAccess")
    canvas.drawCentredString(width / 2, 0.22 * inch, _clean_text(lesson.title))
    canvas.drawRightString(width - 0.34 * inch, 0.22 * inch, f"{page:02d}")
    canvas.restoreState()


def _collect_visuals(visual_paths: list[Path]) -> list[Path]:
    seen: set[str] = set()
    paths: list[Path] = []

    def add(path: Path) -> None:
        if path.suffix.lower() not in IMAGE_EXTENSIONS or not path.exists():
            return
        if path.name in PHOTO_BLACKLIST:
            return
        key = str(path.resolve()).lower()
        if key not in seen:
            seen.add(key)
            paths.append(path)

    for path in visual_paths:
        add(Path(path))
    for directory in [ASSETS_DIR / "approved", ASSETS_DIR / "textures"]:
        if directory.exists():
            for path in sorted(directory.iterdir()):
                add(path)

    return paths


KEYWORD_IMAGE_HINTS: list[tuple[tuple[str, ...], tuple[str, ...]]] = [
    (("moon", "phase", "crescent", "gibbous", "quarter"), ("2k_moon", "moon-phases", "catalog-moon")),
    (("sun", "solar", "star", "stars"), ("catalog-sun", "sdo-sun", "2k_sun", "catalog-stars")),
    (("earth", "home planet", "atmosphere"), ("catalog-earth", "2k_earth", "astronaut-floating")),
    (("mercury",), ("2k_mercury", "catalog-mercury")),
    (("venus",), ("2k_venus", "catalog-venus")),
    (("mars",), ("2k_mars", "catalog-meteor", "catalog-asteroid")),
    (("jupiter",), ("2k_jupiter", "catalog-jupiter")),
    (("saturn",), ("2k_saturn", "catalog-saturn")),
    (("uranus",), ("2k_uranus", "catalog-uranus")),
    (("neptune",), ("2k_neptune", "catalog-neptune")),
    (("asteroid",), ("catalog-asteroid", "catalog-saturn")),
    (("comet",), ("catalog-comet", "catalog-rocket")),
    (("meteor",), ("catalog-meteor", "catalog-stars")),
    (("nebula",), ("catalog-nebula", "astro_eye_nebula", "reference_eye_nebula")),
    (("galaxy", "galaxies", "milky", "deep space"), ("spiral-galaxy", "catalog-galaxy", "catalog-milky-way", "astro_spiral_galaxy")),
    (("telescope", "observatory"), ("catalog-telescope", "spacecraft", "astronaut-floating")),
    (("rocket",), ("catalog-rocket", "spacecraft")),
    (("spacecraft", "astronaut", "station"), ("catalog-spacecraft", "catalog-astronaut", "astronaut-floating")),
    (("orbit", "gravity", "planet", "planets"), ("solar-system", "exoplanet", "catalog-earth", "2k_earth")),
]


class VisualChooser:
    def __init__(self, paths: list[Path]) -> None:
        self.paths = paths
        self.used: dict[Path, int] = {path: 0 for path in paths}

    def pick(self, text: str, fallback_index: int = 0) -> Path | None:
        if not self.paths:
            return None
        text_l = _clean_text(text).lower()
        candidate_scores: dict[Path, int] = {}
        for needles, hints in KEYWORD_IMAGE_HINTS:
            if any(needle in text_l for needle in needles):
                hint_order = {hint: idx for idx, hint in enumerate(hints)}
                for path in self.paths:
                    filename = path.name.lower()
                    matches = [hint_order[hint] for hint in hints if hint in filename]
                    if matches:
                        score = min(matches)
                        candidate_scores[path] = min(candidate_scores.get(path, 999), score)
        if candidate_scores:
            candidate_paths = list(candidate_scores)
        else:
            candidate_paths = self.paths
            candidate_scores = {path: 50 for path in candidate_paths}
        ranked = sorted(
            candidate_paths,
            key=lambda path: (
                candidate_scores.get(path, 50),
                self.used.get(path, 0),
                self.paths.index(path) if path in self.paths else fallback_index,
            ),
        )
        choice = ranked[0]
        self.used[choice] = self.used.get(choice, 0) + 1
        return choice

    def gallery(self, count: int, seed_text: str = "") -> list[Path]:
        selected: list[Path] = []
        for index in range(count):
            path = self.pick(f"{seed_text} gallery {index}", index)
            if path and path not in selected:
                selected.append(path)
        if len(selected) < count:
            for path in self.paths:
                if path not in selected:
                    selected.append(path)
                if len(selected) >= count:
                    break
        return selected[:count]


def _article_paragraphs(lesson: Lesson, title: str, body: str, *, long: bool = True) -> list[str]:
    body = _clean_text(body)
    if not long:
        return [body]
    return [
        body,
        (
            f"In {lesson.title}, this idea is a clue that helps the rest of the page make sense. "
            "Look at the picture first, then read the words slowly. The picture gives your eyes a safe place to start, "
            "and the paragraph gives your brain the explanation."
        ),
        (
            "A good reader can ask: What object is being shown? What is moving? Where does the light come from? "
            "Answering those questions turns a space picture into a clear science idea."
        ),
    ]


def _topic_article(topic: dict[str, str], lesson: Lesson) -> str:
    return _clean_text(f"{topic['body']} {topic['sensory']}")


def _child_activity_step(step: str) -> str:
    text = _clean_text(step)
    replacements = [
        ("Give students ", "Use "),
        ("Give the student ", "Use "),
        ("Ask them to ", "Try to "),
        ("Ask them ", "Try "),
        ("Ask students to ", "Try to "),
        ("One student stands", "One learner stands"),
        ("Another student stands", "Another learner stands"),
        ("A third student walks", "A third learner walks"),
        ("The class says", "Say"),
        ("Explain that ", "Say: "),
        ("Remind students that ", "Remember: "),
        ("Remind learners that ", "Remember: "),
        ("Remind learner that ", "Remember: "),
        ("students", "learners"),
        ("Students", "Learners"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    text = text.replace("Say: scientists", "Say: Scientists")
    return text


def _draw_photo_card(
    canvas: Canvas,
    chooser: VisualChooser,
    title: str,
    body: str,
    x: float,
    y: float,
    width: float,
    height: float,
    *,
    theme: str = "#0f172a",
) -> None:
    path = chooser.pick(title, 0)
    _round_overlay(canvas, x, y, width, height, "#ffffff", 0.92, radius=12)
    if path:
        canvas.setFillColor(colors.HexColor("#0f172a"))
        canvas.roundRect(x + 9, y + height - 76, width - 18, 66, 7, fill=1, stroke=0)
        _draw_image_cover_clipped(canvas, path, x + 11, y + height - 74, width - 22, 62)
    canvas.setFillColor(colors.HexColor(theme))
    canvas.setFont(FONT_BOLD, 11.5)
    canvas.drawString(x + 12, y + height - 92, _clean_text(title)[:42])
    style = _style("CardBody", 8.1, 9.8, "#1f2937")
    _fit_text(canvas, [body], x + 12, y + height - 106, width - 24, height - 120, style)


def _page_cover(canvas: Canvas, lesson: Lesson, expansion: dict, chooser: VisualChooser, page: int) -> None:
    width, height = PORTRAIT
    canvas.setPageSize(PORTRAIT)
    visual = chooser.pick(f"{lesson.title} cover", 0)
    if visual:
        _draw_image_cover(canvas, visual, 0, 0, width, height)
    _solid_rect(canvas, 0, height - 3.55 * inch, width, 3.55 * inch, "#020617")

    canvas.setFillColor(colors.HexColor("#ffb703"))
    canvas.setFont(FONT_BOLD, 13)
    canvas.drawString(0.7 * inch, height - 0.92 * inch, "ASTROACCESS LECTURE")

    y = height - 1.62 * inch
    y = _draw_title(canvas, lesson.title, 0.7 * inch, y, width - 1.4 * inch, 42)
    y -= 0.22 * inch
    intro = (
        f"A photo-rich astronomy book for ages {lesson.age_group}. "
        "Read it page by page, look carefully at each picture, and use the written answers already on the pages."
    )
    _fit_text(
        canvas,
        [expansion.get("hook", lesson.summary), intro],
        0.72 * inch,
        y,
        width - 1.44 * inch,
        2.15 * inch,
        _style("CoverBody", 14, 20, "#ffffff"),
    )

    _round_overlay(canvas, 0.7 * inch, 0.8 * inch, width - 1.4 * inch, 0.88 * inch, "#000000", 1.0, radius=18)
    canvas.setFillColor(colors.HexColor("#ffffff"))
    canvas.setFont(FONT_BOLD, 12)
    canvas.drawString(0.95 * inch, 1.28 * inch, "20 visual pages")
    canvas.setFont(FONT_REGULAR, 10)
    canvas.drawString(0.95 * inch, 1.02 * inch, "source-backed images | complete reading text | review answers included")
    _footer(canvas, page, lesson, width, light=True)


def _page_intro(canvas: Canvas, lesson: Lesson, expansion: dict, chooser: VisualChooser, page: int) -> None:
    width, height = SPREAD
    canvas.setPageSize(SPREAD)
    visual = chooser.pick(f"{lesson.title} intro visual", 1)
    if visual:
        _draw_image_cover(canvas, visual, 0, 0, width * 0.52, height)
        _draw_image_cover(canvas, visual, width * 0.52, 0, width * 0.48, height)
    _solid_rect(canvas, width * 0.52, 0, width * 0.48, height, "#0b3d91")

    x = width * 0.56
    y = height - 0.62 * inch
    y = _draw_title(canvas, f"Start Here: {lesson.title}", x, y, width * 0.38, 32)
    y -= 0.18 * inch
    body = [
        lesson.summary,
        expansion.get("hook", ""),
        "This book is written for the learner, not as a blank teacher outline. Each page already has the explanation, the picture, and the words to say next.",
    ]
    _fit_text(canvas, body, x, y, width * 0.35, 3.25 * inch, _style("WhiteBody", 14.2, 19.5, "#ffffff"))
    _footer(canvas, page, lesson, width, light=True)


def _page_goals(canvas: Canvas, lesson: Lesson, expansion: dict, chooser: VisualChooser, page: int) -> None:
    width, height = SPREAD
    canvas.setPageSize(SPREAD)
    visual = chooser.pick(f"{lesson.title} solar system learning goals", 2)
    _solid_rect(canvas, 0, 0, width, height, "#fff4bf")

    x = 0.55 * inch
    y = height - 0.52 * inch
    canvas.setFillColor(colors.HexColor("#111827"))
    canvas.setFont(FONT_BOLD, 31)
    canvas.drawString(x, y, "What you will learn")
    y -= 0.46 * inch
    canvas.setFont(FONT_REGULAR, 12)
    canvas.drawString(x, y, "Read these goals like signposts. They tell you where the lesson is going.")

    card_w = (width - 1.35 * inch) / 2
    card_h = 0.92 * inch
    start_y = height - 1.75 * inch
    for index, goal in enumerate(lesson.learning_goals[:4]):
        col = index % 2
        row = index // 2
        cx = x + col * (card_w + 0.25 * inch)
        cy = start_y - row * (card_h + 0.25 * inch)
        _round_overlay(canvas, cx, cy - card_h, card_w, card_h, "#ffffff", 0.88, radius=14)
        canvas.setFillColor(colors.HexColor("#f97316"))
        canvas.setFont(FONT_BOLD, 22)
        canvas.drawString(cx + 0.16 * inch, cy - 0.36 * inch, str(index + 1))
        _fit_text(canvas, [goal], cx + 0.52 * inch, cy - 0.18 * inch, card_w - 0.68 * inch, 0.55 * inch, _style("Goal", 12.2, 15.2, "#111827", font=FONT_BOLD))

    path = chooser.pick(f"{lesson.title} key visual", 3)
    if path:
        _round_overlay(canvas, width - 3.35 * inch, 0.62 * inch, 2.8 * inch, 1.72 * inch, "#ffffff", 1.0, radius=16)
        _draw_image_cover_clipped(canvas, path, width - 3.22 * inch, 0.75 * inch, 2.54 * inch, 1.46 * inch)
    _footer(canvas, page, lesson, width, light=False)


def _page_article(
    canvas: Canvas,
    lesson: Lesson,
    chooser: VisualChooser,
    page: int,
    title: str,
    paragraphs: list[str],
    *,
    background_hint: str,
    palette: str = "blue",
) -> None:
    width, height = SPREAD
    canvas.setPageSize(SPREAD)
    visual = chooser.pick(background_hint, page)
    if palette == "yellow":
        _solid_rect(canvas, 0, 0, width, height, "#fff0a6")
        title_color, body_color, panel_color = "#111827", "#111827", "#ffffff"
        light_footer = False
    elif palette == "dark":
        _solid_rect(canvas, 0, 0, width, height, "#020617")
        title_color, body_color, panel_color = "#ffffff", "#ffffff", "#0f172a"
        light_footer = True
    else:
        _solid_rect(canvas, 0, 0, width, height, "#0b3d91")
        title_color, body_color, panel_color = "#ffffff", "#ffffff", "#052c65"
        light_footer = True

    x = 0.58 * inch
    y = height - 0.58 * inch
    y = _draw_title(canvas, title, x, y, width * 0.46, 30, title_color)
    y -= 0.2 * inch
    _fit_text(canvas, paragraphs, x, y, width * 0.43, 3.8 * inch, _style("Article", 12.6, 17.2, body_color))

    panel_x = width * 0.58
    panel_y = 0.72 * inch
    panel_w = width * 0.35
    panel_h = height - 1.55 * inch
    _round_overlay(canvas, panel_x, panel_y, panel_w, panel_h, panel_color, 1.0, radius=18)
    if visual:
        _draw_image_cover_clipped(canvas, visual, panel_x + 0.16 * inch, panel_y + 0.28 * inch, panel_w - 0.32 * inch, panel_h - 0.56 * inch)
    _footer(canvas, page, lesson, width, light=light_footer)


def _page_steps(canvas: Canvas, lesson: Lesson, expansion: dict, chooser: VisualChooser, page: int, step_index: int) -> None:
    step = expansion.get("steps", [])[step_index]
    title = f"Step {step_index + 1}: {step['title']}"
    paragraphs = _article_paragraphs(lesson, step["title"], step["body"], long=True)
    palette = ["dark", "blue", "yellow", "dark"][step_index % 4]
    _page_article(canvas, lesson, chooser, page, title, paragraphs, background_hint=f"{lesson.title} {step['title']}", palette=palette)


def _page_content_cards(canvas: Canvas, lesson: Lesson, chooser: VisualChooser, page: int) -> None:
    width, height = SPREAD
    canvas.setPageSize(SPREAD)
    _solid_rect(canvas, 0, 0, width, height, "#020617")
    x = 0.48 * inch
    y = height - 0.48 * inch
    _draw_title(canvas, "The lesson, page by page", x, y, width - inch, 30)

    card_w = (width - 1.2 * inch) / 2
    card_h = 1.78 * inch
    start_y = height - 1.25 * inch
    for index, block in enumerate(lesson.content_blocks[:4]):
        cx = x + (index % 2) * (card_w + 0.24 * inch)
        cy = start_y - (index // 2) * (card_h + 0.24 * inch) - card_h
        _draw_photo_card(canvas, chooser, block.heading, _clean_text(block.body), cx, cy, card_w, card_h)
    _footer(canvas, page, lesson, width, light=True)


def _page_facts(canvas: Canvas, lesson: Lesson, expansion: dict, chooser: VisualChooser, page: int) -> None:
    facts = expansion.get("source_facts", [])
    paragraphs = [
        "These are the facts to keep. They are written in complete sentences so the page can be read by a child without needing a separate lecture.",
        *facts,
    ]
    _page_article(canvas, lesson, chooser, page, "Facts to keep", paragraphs, background_hint=f"{lesson.title} facts NASA", palette="yellow")


def _page_activity_and_careful(canvas: Canvas, lesson: Lesson, expansion: dict, chooser: VisualChooser, page: int) -> None:
    width, height = SPREAD
    canvas.setPageSize(SPREAD)
    _solid_rect(canvas, 0, 0, width, height, "#0f172a")

    x1 = 0.5 * inch
    x2 = width / 2 + 0.15 * inch
    y = height - 0.55 * inch
    _draw_title(canvas, "Do the activity", x1, y, width * 0.42, 28)
    _round_overlay(canvas, x1, 0.7 * inch, width * 0.43, height - 1.65 * inch, "#ffffff", 0.93, radius=18)
    y1 = height - 1.12 * inch
    canvas.setFillColor(colors.HexColor("#f97316"))
    canvas.setFont(FONT_BOLD, 15)
    canvas.drawString(x1 + 0.2 * inch, y1, _clean_text(expansion.get("activity_title", "Try it together")))
    steps = [f"{i + 1}. {_child_activity_step(step)}" for i, step in enumerate(expansion.get("activity_steps", []))]
    steps.append("Say one final sentence: I can explain this idea using both the picture and the words.")
    _fit_text(canvas, steps, x1 + 0.2 * inch, y1 - 0.25 * inch, width * 0.38, 3.25 * inch, _style("Activity", 10.4, 13.2, "#111827"))
    left_visual = chooser.pick(f"{lesson.title} activity picture", page)
    if left_visual:
        _draw_image_cover_clipped(canvas, left_visual, x1 + 0.2 * inch, 0.96 * inch, width * 0.38, 1.28 * inch)

    _draw_title(canvas, "Careful ideas", x2, y, width * 0.42, 28)
    _round_overlay(canvas, x2, 0.7 * inch, width * 0.42, height - 1.65 * inch, "#ffffff", 0.93, radius=18)
    care: list[str] = []
    for wrong, right in expansion.get("misconceptions", []):
        care.append(f"Not quite: {wrong} Clear idea: {right}")
    if not care:
        care.append("A careful science idea is a sentence that can be checked with evidence.")
    _fit_text(canvas, care, x2 + 0.2 * inch, height - 1.1 * inch, width * 0.37, 3.25 * inch, _style("Careful", 10.2, 13.4, "#111827"))
    right_visual = chooser.pick(f"{lesson.title} careful idea picture", page + 1)
    if right_visual:
        _draw_image_cover_clipped(canvas, right_visual, x2 + 0.2 * inch, 0.96 * inch, width * 0.37, 1.28 * inch)
    _footer(canvas, page, lesson, width, light=True)


def _page_review(canvas: Canvas, lesson: Lesson, expansion: dict, chooser: VisualChooser, page: int) -> None:
    width, height = SPREAD
    canvas.setPageSize(SPREAD)
    visual = chooser.pick(f"{lesson.title} review vocabulary", 14)
    _solid_rect(canvas, 0, 0, width, height, "#fff7ed")
    x = 0.5 * inch
    y = height - 0.48 * inch
    canvas.setFillColor(colors.HexColor("#111827"))
    canvas.setFont(FONT_BOLD, 29)
    canvas.drawString(x, y, "Review with answers")

    answers = LESSON_REVIEW_ANSWERS.get(lesson.slug, [])
    q_style = _style("Question", 8.8, 11.2, "#111827")
    card_w = width * 0.46
    card_h = 0.74 * inch
    top = height - 1.0 * inch
    for index, question in enumerate(expansion.get("quiz", [])[:4]):
        answer = answers[index] if index < len(answers) else "Use the picture and paragraph from the lesson to answer in a complete sentence."
        cx = x
        cy = top - index * (card_h + 0.08 * inch) - card_h
        _round_overlay(canvas, cx, cy, card_w, card_h, "#ffffff", 0.92, radius=12)
        _draw_rich(canvas, f"<b>Q{index + 1}:</b> {escape(_clean_text(question))}<br/><b>A:</b> {escape(_clean_text(answer))}", q_style, cx + 0.12 * inch, cy + card_h - 0.12 * inch, card_w - 0.24 * inch)

    vx = width * 0.55
    canvas.setFont(FONT_BOLD, 20)
    canvas.drawString(vx, height - 1.0 * inch, "Key words")
    vocab_lines = [f"{word}: {definition}" for word, definition in lesson.key_words.items()]
    _fit_text(canvas, vocab_lines, vx, height - 1.25 * inch, width * 0.37, 2.2 * inch, _style("Vocab", 10.6, 13.4, "#111827"))
    review_visual = chooser.pick(f"{lesson.title} review picture", page)
    if review_visual:
        _round_overlay(canvas, vx, 2.25 * inch, width * 0.37, 1.55 * inch, "#ffffff", 1.0, radius=14)
        _draw_image_cover_clipped(canvas, review_visual, vx + 0.08 * inch, 2.33 * inch, width * 0.37 - 0.16 * inch, 1.39 * inch)
    canvas.setFont(FONT_BOLD, 15)
    canvas.setFillColor(colors.HexColor("#0b3d91"))
    canvas.drawString(vx, 1.52 * inch, "Wonder question")
    _fit_text(canvas, [expansion.get("wonder", "What would you like to explore next?")], vx, 1.28 * inch, width * 0.37, 0.8 * inch, _style("Wonder", 11, 14, "#111827"))
    _footer(canvas, page, lesson, width, light=False)


def _page_topics(canvas: Canvas, lesson: Lesson, topics: list[dict[str, str]], chooser: VisualChooser, page: int, page_index: int) -> None:
    width, height = SPREAD
    canvas.setPageSize(SPREAD)
    _solid_rect(canvas, 0, 0, width, height, "#020617")
    x = 0.48 * inch
    y = height - 0.45 * inch
    title_bottom = _draw_title(canvas, "Astronomy picture library", x, y, width - inch, 24)
    canvas.setFillColor(colors.HexColor("#bfdbfe"))
    canvas.setFont(FONT_REGULAR, 9.3)
    canvas.drawString(x, title_bottom - 0.1 * inch, "Four complete mini-readings on this spread. Each card has a picture, a fact paragraph, and a sensory clue.")

    card_w = (width - 1.22 * inch) / 2
    card_h = 2.35 * inch
    start_y = height - 1.25 * inch
    for index, topic in enumerate(topics):
        cx = x + (index % 2) * (card_w + 0.24 * inch)
        cy = start_y - (index // 2) * (card_h + 0.15 * inch) - card_h
        _draw_photo_card(canvas, chooser, topic["title"], _topic_article(topic, lesson), cx, cy, card_w, card_h, theme="#0b3d91")
    _footer(canvas, page, lesson, width, light=True)


def _page_gallery(canvas: Canvas, lesson: Lesson, expansion: dict, chooser: VisualChooser, page: int) -> None:
    width, height = SPREAD
    canvas.setPageSize(SPREAD)
    _solid_rect(canvas, 0, 0, width, height, "#020617")
    x = 0.48 * inch
    y = height - 0.45 * inch
    _draw_title(canvas, "Picture gallery and sources", x, y, width - inch, 27)
    gallery = chooser.gallery(10, lesson.title)
    thumb_w = 1.25 * inch
    thumb_h = 0.86 * inch
    start_x = x
    start_y = height - 1.25 * inch
    for index, path in enumerate(gallery):
        cx = start_x + (index % 5) * (thumb_w + 0.14 * inch)
        cy = start_y - (index // 5) * (thumb_h + 0.38 * inch) - thumb_h
        _round_overlay(canvas, cx - 4, cy - 4, thumb_w + 8, thumb_h + 8, "#ffffff", 0.85, radius=8)
        _draw_image_cover_clipped(canvas, path, cx, cy, thumb_w, thumb_h)
        canvas.setFillColor(colors.HexColor("#dbeafe"))
        canvas.setFont(FONT_REGULAR, 5.6)
        canvas.drawString(cx, cy - 0.13 * inch, _clean_text(path.stem)[:26])

    left_text = [
        "How to read this book: choose one page, look at the picture, read the paragraph, then say one complete sentence about what you noticed.",
        "This design uses large visuals, calm spacing, strong contrast, and repeated visual anchors to support young readers who need clear structure.",
    ]
    _fit_text(canvas, left_text, x, 1.85 * inch, width * 0.44, 1.1 * inch, _style("GalleryText", 10.2, 13.4, "#ffffff"))

    source_lines = [f"{source['title']} - {source['attribution']}" for source in lesson.source_notes[:5]]
    source_lines.append("NASA Images and project-approved visual catalog. Use subject to source media guidelines.")
    _fit_text(canvas, source_lines, width * 0.54, 1.85 * inch, width * 0.39, 1.1 * inch, _style("Sources", 8.0, 10.4, "#dbeafe"))
    _footer(canvas, page, lesson, width, light=True)


def export_pdf_packet(
    lesson: Lesson,
    output_dir: Path,
    visual_paths: list[Path],
    overwrite: bool = False,
) -> Path:
    _register_fonts()
    target = safe_output_path(output_dir / f"{lesson.slug}-packet.pdf", overwrite=overwrite)
    expansion = get_lesson_expansion(lesson)
    visuals = _collect_visuals(visual_paths)
    chooser = VisualChooser(visuals)

    canvas = Canvas(str(target), pagesize=PORTRAIT, pageCompression=1)
    canvas.setTitle(f"{lesson.title} | AstroAccess")
    canvas.setAuthor("AstroAccess")

    page = 1
    _page_cover(canvas, lesson, expansion, chooser, page)
    canvas.showPage()

    page += 1
    _page_intro(canvas, lesson, expansion, chooser, page)
    canvas.showPage()

    page += 1
    _page_goals(canvas, lesson, expansion, chooser, page)
    canvas.showPage()

    big_picture = list(expansion.get("big_picture", []))
    while len(big_picture) < 3:
        big_picture.append(lesson.summary)
    palettes = ["yellow", "blue", "dark"]
    for index, paragraph in enumerate(big_picture[:3]):
        page += 1
        _page_article(
            canvas,
            lesson,
            chooser,
            page,
            f"Big idea {index + 1}",
            _article_paragraphs(lesson, f"Big idea {index + 1}", paragraph, long=True),
            background_hint=f"{lesson.title} big idea {index + 1}",
            palette=palettes[index % len(palettes)],
        )
        canvas.showPage()

    steps = list(expansion.get("steps", []))
    while len(steps) < 4:
        steps.append({"title": lesson.title, "body": lesson.summary})
    expansion["steps"] = steps
    for step_index in range(4):
        page += 1
        _page_steps(canvas, lesson, expansion, chooser, page, step_index)
        canvas.showPage()

    page += 1
    _page_content_cards(canvas, lesson, chooser, page)
    canvas.showPage()

    page += 1
    _page_facts(canvas, lesson, expansion, chooser, page)
    canvas.showPage()

    page += 1
    _page_activity_and_careful(canvas, lesson, expansion, chooser, page)
    canvas.showPage()

    page += 1
    _page_review(canvas, lesson, expansion, chooser, page)
    canvas.showPage()

    topics = list(expansion.get("topic_library") or ASTRO_TOPIC_LIBRARY)
    while len(topics) < 20:
        topics.extend(ASTRO_TOPIC_LIBRARY)
    for topic_page in range(5):
        page += 1
        _page_topics(canvas, lesson, topics[topic_page * 4 : topic_page * 4 + 4], chooser, page, topic_page)
        canvas.showPage()

    page += 1
    _page_gallery(canvas, lesson, expansion, chooser, page)

    canvas.save()
    return target
