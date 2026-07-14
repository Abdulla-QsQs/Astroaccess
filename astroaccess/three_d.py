from __future__ import annotations

import shutil
import struct
import subprocess
from difflib import get_close_matches
from html import escape
from pathlib import Path
from typing import Any
from urllib.request import urlopen

import yaml

from .paths import CATALOG_DIR, OUTPUTS_DIR
from .safe_io import ensure_directory, safe_output_path, write_text


CATALOG_PATH = CATALOG_DIR / "three_d.yaml"
MODEL_DIR = OUTPUTS_DIR / "models"
DRACO_MARKER = b"KHR_draco_mesh_compression"


def load_3d_catalog() -> list[dict[str, Any]]:
    with CATALOG_PATH.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return list(data.get("objects", []))


def get_3d_object(object_id: str) -> dict[str, Any]:
    for item in load_3d_catalog():
        if item["id"] == object_id:
            return item
    available = ", ".join(item["id"] for item in load_3d_catalog())
    raise FileNotFoundError(f"3D object '{object_id}' not found. Available: {available}")


def resolve_3d_choice(choice: str) -> dict[str, Any]:
    """Resolve either an exact object id or a category name to a catalog item."""
    aliases = {
        "asteriod": "asteroid",
        "astroid": "asteroid",
        "meteor": "asteroid",
        "meteorite": "asteroid",
        "solar": "solar-system",
        "solarsystem": "solar-system",
        "solar_system": "solar-system",
        "planets": "solar-system",
        "milkyway": "milky-way",
        "nebula": "colorful-nebula",
        "nebulas": "colorful-nebula",
        "galaxies": "spiral-galaxy",
        "asteroidbelt": "asteroid-belt",
        "asteroid_belt": "asteroid-belt",
        "asteroids": "asteroid-belt",
        "astronauts": "astronaut",
        "space-shuttle": "space-shuttle",
        "spaceshuttle": "space-shuttle",
        "shuttle": "space-shuttle",
        "spacecraft": "space-shuttle",
        "rocket": "ares-1-rocket",
        "rockets": "ares-1-rocket",
        "jupiter-c": "explorer-jupiter-c-rocket",
        "explorer": "explorer-jupiter-c-rocket",
        "lunar": "apollo-lunar-module",
        "lander": "apollo-lunar-module",
        "moon-lander": "apollo-lunar-module",
        "moonlander": "apollo-lunar-module",
        "telescope": "hubble-space-telescope",
        "telescopes": "hubble-space-telescope",
        "hubble": "hubble-space-telescope",
        "jwst": "james-webb-space-telescope",
        "webb": "james-webb-space-telescope",
        "orbiter": "lunar-reconnaissance-orbiter",
        "star": "sun",
    }
    choice = aliases.get(choice.strip().lower(), choice.strip().lower())
    catalog = load_3d_catalog()
    for item in catalog:
        if item["id"] == choice:
            return item
    matches = [item for item in catalog if item["category"] == choice]
    if matches:
        return matches[0]
    categories = sorted({item["category"] for item in catalog if item["format"].lower() in {"glb", "stl", "obj", "procedural"}})
    ids = [item["id"] for item in catalog]
    options = categories + ids
    suggestion = get_close_matches(choice, options, n=1)
    hint = f" Did you mean '{suggestion[0]}'?" if suggestion else ""
    raise FileNotFoundError(
        f"3D choice '{choice}' not found.{hint} Use a category {categories} or an id {ids}."
    )


def local_model_path(item: dict[str, Any]) -> Path:
    suffix = "." + item["format"].lower()
    return MODEL_DIR / f"{item['id']}{suffix}"


def model_file_looks_complete(path: Path, item: dict[str, Any] | None = None) -> bool:
    if not path.exists():
        return False
    fmt = (item or {}).get("format", path.suffix.lstrip(".")).lower()
    if fmt != "glb":
        return path.stat().st_size > 0
    try:
        with path.open("rb") as handle:
            header = handle.read(12)
        if len(header) != 12 or header[:4] != b"glTF":
            return False
        _magic, version, declared_length = struct.unpack("<4sII", header)
        return version == 2 and declared_length == path.stat().st_size
    except OSError:
        return False


def glb_uses_draco(path: Path) -> bool:
    if path.suffix.lower() != ".glb" or not path.exists():
        return False
    try:
        with path.open("rb") as handle:
            data = handle.read(16384)
        return DRACO_MARKER in data
    except OSError:
        return False


def model_file_ready_for_opengl(path: Path, item: dict[str, Any] | None = None) -> bool:
    return model_file_looks_complete(path, item) and not glb_uses_draco(path)


def _decode_draco_glb(path: Path) -> None:
    if not glb_uses_draco(path):
        return
    decoded = path.with_name(f"{path.stem}-decoded{path.suffix}")
    npx = shutil.which("npx.cmd") or shutil.which("npx")
    if not npx:
        raise ValueError("This NASA GLB uses Draco compression, but npx was not found on PATH.")
    try:
        subprocess.run(
            [npx, "--yes", "@gltf-transform/cli", "copy", str(path), str(decoded)],
            check=True,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValueError(
            "This NASA GLB uses Draco compression. Install/allow glTF-Transform via "
            "`npx --yes @gltf-transform/cli` so AstroAccess can decode it for the local OpenGL viewer."
        ) from exc
    shutil.move(str(decoded), str(path))


def download_3d_object(object_id: str, overwrite: bool = False) -> Path:
    item = resolve_3d_choice(object_id)
    if item["format"].lower() == "procedural":
        raise ValueError(f"{item['title']} is generated procedurally and does not need downloading.")
    ensure_directory(MODEL_DIR)
    existing = local_model_path(item)
    if existing.exists() and not overwrite:
        if model_file_ready_for_opengl(existing, item):
            return existing
        if model_file_looks_complete(existing, item) and glb_uses_draco(existing):
            _decode_draco_glb(existing)
            if model_file_ready_for_opengl(existing, item):
                return existing
    target = safe_output_path(local_model_path(item), overwrite=overwrite or existing.exists())
    with urlopen(item["asset_url"], timeout=60) as response:
        with target.open("wb") as handle:
            shutil.copyfileobj(response, handle)
    if not model_file_looks_complete(target, item):
        raise ValueError(f"Downloaded 3D model is incomplete or invalid: {target}")
    _decode_draco_glb(target)
    if not model_file_ready_for_opengl(target, item):
        raise ValueError(f"Downloaded 3D model is not ready for the OpenGL viewer: {target}")
    return target


def export_3d_viewer(object_id: str, output_dir: Path, prefer_local: bool = True, overwrite: bool = False) -> Path:
    item = resolve_3d_choice(object_id)
    ensure_directory(output_dir)
    model_path = local_model_path(item)
    if prefer_local and model_path.exists():
        try:
            src = model_path.relative_to(output_dir).as_posix()
        except ValueError:
            src = model_path.as_posix()
    else:
        src = item["asset_url"]
    body = _viewer_body(item, src)
    target = output_dir / f"{object_id}-3d-viewer.html"
    return write_text(target, body, overwrite=overwrite)


def _viewer_body(item: dict[str, Any], src: str) -> str:
    title = escape(item["title"])
    attribution = escape(item["attribution"])
    page_url = escape(item["page_url"])
    fmt = item["format"].lower()
    if fmt == "procedural":
        visual = f"""
        <div class="notice">
          <h2>Native OpenGL scene</h2>
          <p>This object is generated as a clean local 3D scene inside the AstroAccess viewer.</p>
          <p>Open it from CMD:</p>
          <pre>astro view {escape(item["id"])}</pre>
          <p>No web model download is required.</p>
        </div>
        """
        script = ""
    elif fmt == "glb":
        visual = f"""
        <model-viewer src="{escape(src)}" camera-controls auto-rotate shadow-intensity="0.7"
          style="width:100%;height:560px;background:#07111f;border-radius:24px;">
        </model-viewer>
        """
        script = '<script type="module" src="https://unpkg.com/@google/model-viewer/dist/model-viewer.min.js"></script>'
    elif fmt in {"jpg", "png", "jpeg"}:
        visual = f'<img src="{escape(src)}" alt="{title}" style="max-width:100%;border-radius:24px;background:#07111f;">'
        script = ""
    else:
        visual = f"""
        <div class="notice">
          <p>This object is a {escape(fmt.upper())} file. Download it for a 3D-printing or STL viewer workflow.</p>
          <p><a href="{escape(src)}">Open source asset</a></p>
        </div>
        """
        script = ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{title} | AstroAccess 3D Viewer</title>
  {script}
  <style>
    body {{ margin:0; background:#020617; color:#f8fafc; font-family:Arial, Helvetica, sans-serif; }}
    main {{ max-width:1100px; margin:0 auto; padding:42px; }}
    h1 {{ font-size:46px; margin:0 0 10px; }}
    p {{ font-size:20px; line-height:1.5; color:#dbeafe; }}
    pre {{ font-size:22px; background:#020617; border:1px solid #38bdf8; padding:18px; border-radius:14px; overflow:auto; }}
    a {{ color:#93c5fd; }}
    .notice {{ border:2px solid #38bdf8; border-radius:20px; padding:28px; background:#082f49; }}
  </style>
</head>
<body>
<main>
  <h1>{title}</h1>
  <p>Category: {escape(item["category"])} | Format: {escape(fmt.upper())}</p>
  {visual}
  <p>Attribution: {attribution}</p>
  <p>Source page: <a href="{page_url}">{page_url}</a></p>
</main>
</body>
</html>
"""
