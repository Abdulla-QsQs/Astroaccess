from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


DEEP_SPACE_TEXTURE_FILES = {
    "spiral_galaxy": "astro_spiral_galaxy_glow.png",
    "milky_way": "astro_milky_way_map_glow.png",
    "nebula": "astro_reference_eye_nebula_shell_filled.png",
    "nebula_eye": "astro_nebula_center_eye.png",
}


def ensure_deep_space_textures(texture_dir: Path) -> None:
    texture_dir.mkdir(parents=True, exist_ok=True)
    targets = {name: texture_dir / filename for name, filename in DEEP_SPACE_TEXTURE_FILES.items()}
    if not targets["spiral_galaxy"].exists():
        _make_galaxy(targets["spiral_galaxy"], milky_way=False)
    if not targets["milky_way"].exists():
        _make_galaxy(targets["milky_way"], milky_way=True)
    if not targets["nebula"].exists():
        _make_eye_nebula_shell(targets["nebula"])
    if not targets["nebula_eye"].exists():
        _make_nebula_center_eye(targets["nebula_eye"])


def _composite_blur(base: Image.Image, layer: Image.Image, blur: float) -> None:
    base.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))
    base.alpha_composite(layer)


def _make_galaxy(path: Path, *, milky_way: bool) -> None:
    size = 1400
    cx = cy = size // 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    arm_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(arm_layer, "RGBA")

    for ring in range(1, 7):
        r = 95 + ring * 85
        d.ellipse((cx - r, cy - int(r * 0.72), cx + r, cy + int(r * 0.72)), outline=(90, 128, 190, 35), width=3)
    for deg in range(0, 360, 30):
        a = math.radians(deg)
        d.line((cx, cy, cx + math.cos(a) * 620, cy + math.sin(a) * 445), fill=(90, 128, 190, 30), width=2)

    arms = 4 if milky_way else 3
    for arm in range(arms):
        last: tuple[float, float] | None = None
        for i in range(360):
            t = i / 26.0
            r = 44 + t * 37
            angle = t * 0.78 + arm * (2 * math.pi / arms)
            wobble = math.sin(t * 2.3 + arm) * 12
            x = cx + math.cos(angle) * (r + wobble)
            y = cy + math.sin(angle) * (r + wobble) * 0.72
            if last:
                color = (145, 184, 255, 84) if arm % 2 == 0 else (255, 205, 170, 66)
                d.line((last[0], last[1], x, y), fill=color, width=9)
            last = (x, y)
    _composite_blur(img, arm_layer, 24)

    stars = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(stars, "RGBA")
    for i in range(5200):
        arm = i % arms
        t = (i % 1300) / 92.0
        r = 55 + t * 41
        angle = t * 0.78 + arm * (2 * math.pi / arms) + math.sin(i * 0.019) * 0.24
        jitter = math.sin(i * 12.9898) * 36
        x = cx + math.cos(angle) * (r + jitter)
        y = cy + math.sin(angle) * (r + jitter) * 0.72 + math.sin(i * 0.21) * 16
        if 0 <= x < size and 0 <= y < size:
            if i % 13 == 0:
                color = (255, 224, 168, 230)
                rad = 2.2
            elif i % 7 == 0:
                color = (180, 205, 255, 190)
                rad = 1.6
            else:
                color = (210, 226, 255, 170)
                rad = 1.25
            sd.ellipse((x - rad, y - rad, x + rad, y + rad), fill=color)
    img.alpha_composite(stars)

    core = Image.new("RGBA", img.size, (0, 0, 0, 0))
    cd = ImageDraw.Draw(core, "RGBA")
    for radius, alpha in [(175, 45), (120, 92), (70, 170), (35, 245)]:
        cd.ellipse((cx - radius, cy - int(radius * 0.62), cx + radius, cy + int(radius * 0.62)), fill=(255, 219, 128, alpha))
    img.alpha_composite(core.filter(ImageFilter.GaussianBlur(16)))
    img.alpha_composite(core)

    if milky_way:
        marker = Image.new("RGBA", img.size, (0, 0, 0, 0))
        md = ImageDraw.Draw(marker, "RGBA")
        sx, sy = cx + 250, cy + 150
        md.ellipse((sx - 10, sy - 10, sx + 10, sy + 10), fill=(255, 255, 120, 255))
        md.ellipse((sx - 24, sy - 24, sx + 24, sy + 24), outline=(255, 255, 180, 160), width=4)
        img.alpha_composite(marker)

    img.resize((1024, 1024), Image.Resampling.LANCZOS).save(path)


def _make_eye_nebula_shell(path: Path) -> None:
    width = 1400
    height = 700
    pixels = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    px = pixels.load()

    for y in range(height):
        lat = (y / (height - 1) - 0.5) * math.pi
        lat_abs = abs(lat) / (math.pi / 2.0)
        equator = math.exp(-(lat / 0.72) ** 2)
        polar_red = math.exp(-((lat_abs - 0.62) / 0.32) ** 2)
        for x in range(width):
            lon = (x / (width - 1)) * 2.0 * math.pi
            cloud = (
                0.50
                + 0.22 * math.sin(lon * 3.0 + lat * 1.8)
                + 0.16 * math.sin(lon * 7.0 - lat * 4.2)
                + 0.10 * math.sin(lon * 13.0 + lat * 6.0)
            )
            cloud = max(0.0, min(1.0, cloud))
            warm = max(0.0, min(1.0, equator * (0.78 + 0.32 * cloud)))
            red = max(0.0, min(1.0, polar_red * (0.62 + 0.40 * cloud)))

            r = int(255 * min(1.0, 0.18 + 0.78 * red + 0.92 * warm))
            g = int(255 * min(1.0, 0.05 + 0.18 * red + 0.76 * warm))
            b = int(255 * min(1.0, 0.06 + 0.12 * red + 0.48 * warm))
            alpha = int(255 * min(0.86, 0.08 + 0.50 * warm + 0.34 * red))
            px[x, y] = (r, g, b, alpha)

    stars = Image.new("RGBA", pixels.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(stars, "RGBA")
    for i in range(900):
        x = int((math.sin(i * 127.1) * 43758.5453 % 1.0) * width)
        y = int((math.sin(i * 311.7 + 8.2) * 24634.6345 % 1.0) * height)
        if i % 5 == 0:
            d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(255, 236, 204, 130))
        else:
            d.point((x, y), fill=(255, 244, 220, 85))
    pixels.alpha_composite(stars.filter(ImageFilter.GaussianBlur(0.35)))
    pixels.filter(ImageFilter.GaussianBlur(1.2)).save(path)


def _make_nebula_center_eye(path: Path) -> None:
    width = 1024
    height = 512
    img = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    px = img.load()

    for y in range(height):
        v = y / (height - 1)
        lat = (v - 0.5) * math.pi
        polar_softening = 0.82 + 0.18 * math.cos(lat) ** 2
        for x in range(width):
            u = x / (width - 1)
            lon = u * 2.0 * math.pi
            cloud = (
                0.56
                + 0.110 * math.sin(lon * 1.25 + lat * 0.85)
                + 0.075 * math.sin(lon * 2.35 - lat * 1.70)
                + 0.045 * math.sin(lon * 4.80 + math.sin(lat * 2.40) * 1.55)
            )
            cloud = max(0.0, min(1.0, cloud))
            equatorial_haze = math.exp(-(lat / 0.92) ** 2)
            cool_depth = math.exp(-((lat + 0.16) / 0.62) ** 2)

            red = int((20 + 20 * cloud + 16 * equatorial_haze) * polar_softening)
            green = int((92 + 42 * cloud + 62 * equatorial_haze + 16 * cool_depth) * polar_softening)
            blue = int((118 + 52 * cloud + 92 * equatorial_haze + 18 * cool_depth) * polar_softening)
            shade = int(18 * cool_depth)
            px[x, y] = (
                max(0, min(255, red - shade)),
                max(0, min(255, green - shade)),
                max(0, min(255, blue - shade)),
                255,
            )

    img = img.filter(ImageFilter.GaussianBlur(1.3))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(56):
        u = (math.sin(i * 42.73) * 43758.5453) % 1.0
        v = 0.18 + ((math.sin(i * 17.17 + 3.0) * 18231.77) % 1.0) * 0.64
        x = int(u * width)
        y = int(v * height)
        r = 1 + (i % 3)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(190, 244, 255, 54))
    img.save(path)
