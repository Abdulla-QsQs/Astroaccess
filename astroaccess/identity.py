from __future__ import annotations

import math
import os
import sys
import time
from pathlib import Path

try:  # Keeps ANSI colors reliable in Windows CMD/PowerShell.
    from colorama import just_fix_windows_console

    just_fix_windows_console()
except Exception:
    pass

try:
    from PIL import Image
except Exception:  # pragma: no cover - only used if Pillow is unavailable.
    Image = None  # type: ignore[assignment]


RESET = "\033[0m"
BOLD = "\033[1m"
BLINK = "\033[5m"
RED = "\033[91m"
DIM_RED = "\033[31m"
CYAN = "\033[96m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
WHITE = "\033[97m"
DIM = "\033[2m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"

TEXTURE_DIR = Path(__file__).resolve().parent / "data" / "assets" / "textures"


ASTRO_WORDMARK = r"""
     _        _              ___
    / \   ___| |_ _ __ ___  / _ \ _ __   ___ _ __
   / _ \ / __| __| '__/ _ \| | | | '_ \ / _ \ '_ \
  / ___ \\__ \ |_| | | (_) | |_| | |_) |  __/ | | |
 /_/   \_\___/\__|_|  \___/ \___/| .__/ \___|_| |_|
                                 |_|
"""


PLANETS: tuple[dict[str, str], ...] = (
    {"name": "mercury", "texture": "2k_mercury.jpg", "chars": " .:-=+*#%@@"},
    {"name": "venus", "texture": "2k_venus_surface.jpg", "chars": " .:coO08B@@"},
    {"name": "earth", "texture": "2k_earth_daymap.jpg", "chars": " .:vcxX8B@@"},
    {"name": "mars", "texture": "2k_mars.jpg", "chars": " .:/rR#M@@@"},
    {"name": "jupiter", "texture": "2k_jupiter.jpg", "chars": " .:-=oO0#@"},
    {"name": "saturn", "texture": "2k_saturn.jpg", "chars": " .:-=+*#%@@"},
    {"name": "uranus", "texture": "2k_uranus.jpg", "chars": " .:~+ox0@@"},
    {"name": "neptune", "texture": "2k_neptune.jpg", "chars": " .:vcxXO0@@"},
)

FALLBACK_SATURN = [
    "                    __..-----..__                    ",
    "           __..--''              ''--..__             ",
    "     __.--''        .-''''''-.          ''--.__       ",
    "  .-______________ /  @@@@@@  \\ ______________-.     ",
    " /_______________ |  @@@@@@@@  | ________________\\    ",
    "                 \\  @@@@@@  /                       ",
    "                  '-.____.-'                         ",
    "            __..--''      ''--..__                   ",
]


def _ansi_enabled() -> bool:
    if os.environ.get("ASTRO_NO_COLOR"):
        return False
    return bool(os.environ.get("ASTRO_FORCE_COLOR")) or sys.stdout.isatty()


def _animation_enabled() -> bool:
    if os.environ.get("ASTRO_NO_ANIMATION"):
        return False
    return bool(os.environ.get("ASTRO_FORCE_ANIMATION")) or sys.stdout.isatty()


def _paint(text: str, color: str) -> str:
    if not _ansi_enabled():
        return text
    return f"{color}{text}{RESET}"


def _paint_rgb(char: str, rgb: tuple[int, int, int]) -> str:
    if not _ansi_enabled():
        return char
    r, g, b = rgb
    return f"\033[38;2;{r};{g};{b}m{char}{RESET}"


def clear_screen() -> None:
    if os.name == "nt":
        os.system("cls")
    else:
        sys.stdout.write("\033[2J\033[H")


def safe_write(text: str) -> None:
    encoding = sys.stdout.encoding or "utf-8"
    sys.stdout.write(text.encode(encoding, errors="replace").decode(encoding, errors="replace"))


def _open_texture(texture: str):
    if Image is None:
        return None
    path = TEXTURE_DIR / texture
    if not path.exists():
        return None
    return Image.open(path).convert("RGB")


def _shade_rgb(rgb: tuple[int, int, int], nx: float, ny: float, nz: float) -> tuple[int, int, int]:
    limb = 0.48 + 0.52 * max(0.0, nz)
    key = 0.92 + 0.20 * max(0.0, 0.58 * nz - 0.28 * nx - 0.10 * ny)
    return tuple(max(0, min(255, int(channel * limb * key + 16))) for channel in rgb)


def _char_for(rgb: tuple[int, int, int], chars: str) -> str:
    r, g, b = rgb
    luma = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
    index = min(len(chars) - 1, max(0, int(luma * (len(chars) - 1))))
    return chars[index]


def _sample_sphere(image, nx: float, ny: float) -> tuple[int, int, int]:
    nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
    lon = (math.atan2(nx, nz) / (2.0 * math.pi) + 0.5) % 1.0
    lat = 0.5 - math.asin(max(-1.0, min(1.0, ny))) / math.pi
    x = int(lon * (image.width - 1))
    y = int(lat * (image.height - 1))
    rgb = image.getpixel((x, y))
    return _shade_rgb(rgb, nx, ny, nz)


def _ring_rgb(x: int, y: int, width: int, height: int) -> tuple[int, int, int] | None:
    cx = (width - 1) / 2.0
    cy = (height - 1) / 2.0
    nx = (x - cx) / (width * 0.47)
    ny = (y - cy) / (height * 0.17)
    value = nx * nx + ny * ny
    inner = 0.62
    outer = 1.06
    if inner < value < outer and abs(ny) < 1.18:
        band = 1.0 - abs((value - (inner + outer) / 2.0) / ((outer - inner) / 2.0))
        shade = 0.42 + 0.58 * max(0.0, band)
        return (min(255, int(238 * shade + 12)), min(255, int(212 * shade + 12)), min(255, int(150 * shade + 12)))
    return None


def _planet_ascii(planet: dict[str, str], *, width: int = 66, height: int = 31) -> list[str]:
    image = _open_texture(planet["texture"])
    if image is None:
        return FALLBACK_SATURN

    chars = planet["chars"]
    lines: list[str] = []
    cx = (width - 1) / 2.0
    cy = (height - 1) / 2.0
    sphere_rx = width * (0.34 if planet["name"] == "saturn" else 0.43)
    sphere_ry = height * (0.39 if planet["name"] == "saturn" else 0.46)

    for y in range(height):
        pieces: list[str] = []
        for x in range(width):
            nx = (x - cx) / sphere_rx
            ny = (y - cy) / sphere_ry
            ring = _ring_rgb(x, y, width, height) if planet["name"] == "saturn" else None
            inside = nx * nx + ny * ny <= 1.0

            if ring is not None and not inside:
                char = _char_for(ring, " .:-=+*#%@")
                pieces.append(_paint_rgb(char, ring))
                continue

            if not inside:
                pieces.append(" ")
                continue

            rgb = _sample_sphere(image, nx, ny)
            char = _char_for(rgb, chars)
            if ring is not None and abs(ny) < 0.12:
                # Front ring crossing the body.
                rgb = tuple(min(255, int(channel * 1.28 + 24)) for channel in ring)
                char = _char_for(rgb, " .:-=+*#%@")
            pieces.append(_paint_rgb(char, rgb))
        lines.append("".join(pieces).rstrip())
    return lines


def _box(lines: list[str], *, width: int, title: str = "") -> list[str]:
    top_title = f" {title} " if title else ""
    top = "+" + top_title + "-" * max(0, width - len(top_title)) + "+"
    boxed = [top]
    for line in lines:
        visible_len = len(_strip_ansi(line))
        boxed.append("|" + line + " " * max(0, width - visible_len) + "|")
    boxed.append("+" + "-" * width + "+")
    return boxed


def _strip_ansi(text: str) -> str:
    output: list[str] = []
    in_escape = False
    for char in text:
        if char == "\033":
            in_escape = True
            continue
        if in_escape:
            if char.isalpha():
                in_escape = False
            continue
        output.append(char)
    return "".join(output)


def _default_left_lines(planet_name: str) -> list[str]:
    return [
        _paint("ASTROACCESS MENU", RED + BOLD),
        "",
        "Type a number.",
        "",
        "1. Catalog",
        "2. View 3D object",
        "3. Build lesson packet",
        "4. Lesson list",
        "5. 3D visual QA",
        "6. Help / controls",
        "0. Exit",
        "",
        _paint("ACTIVE PLANET", CYAN + BOLD),
        planet_name.lower(),
    ]


def dashboard_frame(
    *,
    left_lines: list[str] | None = None,
    panel_title: str = "ASTROACCESS",
    planet_index: int = 0,
    animated: bool = True,
) -> str:
    art_width = 66
    art_height = 31
    left_width = 34
    planet = PLANETS[planet_index % len(PLANETS)]
    planet_name = planet["name"].upper()
    spinner = ("|", "/", "-", "\\")[planet_index % 4]
    reverse_spinner = ("\\", "-", "/", "|")[planet_index % 4]
    blink_style = BLINK if animated and planet_index % 2 == 0 else ""

    if left_lines is None:
        left_lines = _default_left_lines(planet_name)
    while len(left_lines) < art_height + 4:
        left_lines.append("")

    planet_title = _paint(f"{planet_name:^66}", RED + BOLD)
    right_lines = [planet_title, *_planet_ascii(planet, width=art_width, height=art_height)]
    footer = f"{spinner}  ASTROACCESS  {reverse_spinner}"
    right_lines.append(_paint(f"{footer:^66}", RED + BOLD + blink_style))
    right_lines.append(_paint(f"{'.  .  *  verified planet renderer  *  .  .':^66}", DIM_RED))

    left_box = _box(left_lines[: len(right_lines)], width=left_width, title=panel_title[:30])
    right_box = _box(right_lines, width=art_width, title="")
    rows = max(len(left_box), len(right_box))
    left_box += [" " * (left_width + 2)] * (rows - len(left_box))
    right_box += [" " * (art_width + 2)] * (rows - len(right_box))
    return "\n".join(f"{left}  {right}" for left, right in zip(left_box, right_box))


def planet_count() -> int:
    return len(PLANETS)


def _exit_requested() -> bool:
    if os.name != "nt":
        return False
    try:
        import msvcrt

        if not msvcrt.kbhit():
            return False
        key = msvcrt.getwch().lower()
        return key in {"q", "\x1b", "0"}
    except Exception:
        return False


def show_intro(*, delay: float = 1.0, loop: bool = False) -> None:
    """Animate a single clean planet ASCII viewport."""
    animated = _animation_enabled()
    frames = PLANETS if animated else (PLANETS[5],)
    if animated:
        safe_write(HIDE_CURSOR)
    try:
        while True:
            for index, _planet in enumerate(frames):
                if animated:
                    clear_screen()
                safe_write(dashboard_frame(planet_index=index, animated=animated))
                safe_write("\n")
                sys.stdout.flush()
                if animated:
                    time.sleep(delay)
                if _exit_requested():
                    return
            if not loop:
                return
    finally:
        if animated:
            safe_write(SHOW_CURSOR)
            sys.stdout.flush()


def banner(color: bool = False) -> str:
    use_color = color and _ansi_enabled()
    line = "=" * 78
    if not use_color:
        return "\n".join(
            [
                line,
                ASTRO_WORDMARK.strip("\n"),
                "                         AstroAccess CLI",
                line,
                "[stamp] source-backed | NASA + public assets + offline packets",
                "[mode ] accessible lessons | clean exports | audio | 3D catalog",
                line,
            ]
        )
    wordmark_lines = ASTRO_WORDMARK.strip("\n").splitlines()
    colored_wordmark = "\n".join(
        f"{[CYAN, BLUE, MAGENTA, GREEN, CYAN, BLUE][index % 6]}{line_text}{RESET}"
        for index, line_text in enumerate(wordmark_lines)
    )
    return "\n".join(
        [
            f"{CYAN}{line}{RESET}",
            colored_wordmark,
            f"{RED}{BOLD}                         AstroAccess CLI{RESET}",
            f"{CYAN}{line}{RESET}",
            f"{YELLOW}[stamp]{RESET} {GREEN}source-backed{RESET} | NASA + public assets + offline packets",
            f"{MAGENTA}[mode ]{RESET} accessible lessons | clean exports | audio | {BLUE}3D catalog{RESET}",
            f"{CYAN}{line}{RESET}",
        ]
    )


def loading(message: str, *, cycles: int = 28, delay: float = 0.035) -> None:
    """Animated loading bar for CMD/PowerShell."""
    if not _animation_enabled():
        return
    width = 28
    safe_write(HIDE_CURSOR)
    try:
        for index in range(cycles + 1):
            done = int(width * index / max(1, cycles))
            bar = "#" * done + "." * (width - done)
            spinner = ("|", "/", "-", "\\")[index % 4]
            safe_write(f"\r{_paint(spinner, RED)} {message} {_paint(f'[{bar}]', CYAN)} {int(index * 100 / max(1, cycles)):3d}%")
            sys.stdout.flush()
            time.sleep(delay)
        safe_write("\n")
    finally:
        safe_write(SHOW_CURSOR)
        sys.stdout.flush()
