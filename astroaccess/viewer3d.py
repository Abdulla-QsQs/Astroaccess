from __future__ import annotations

import os
import sys
import math
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import numpy as np
import pygame
import trimesh
from PIL import Image
from OpenGL.GL import (
    GL_AMBIENT,
    GL_AMBIENT_AND_DIFFUSE,
    GL_BLEND,
    GL_COLOR_BUFFER_BIT,
    GL_COLOR_MATERIAL,
    GL_COMPILE,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_DIFFUSE,
    GL_FRONT_AND_BACK,
    GL_LEQUAL,
    GL_LINEAR,
    GL_LINES,
    GL_LIGHT0,
    GL_LIGHT1,
    GL_LIGHTING,
    GL_LINE_LOOP,
    GL_LINE_STRIP,
    GL_MODELVIEW,
    GL_ONE,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_REPEAT,
    GL_POSITION,
    GL_PROJECTION,
    GL_POINTS,
    GL_QUADS,
    GL_RGB,
    GL_RGBA,
    GL_SHININESS,
    GL_SMOOTH,
    GL_SPECULAR,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TEXTURE_WRAP_S,
    GL_TEXTURE_WRAP_T,
    GL_TRIANGLES,
    GL_TRIANGLE_STRIP,
    GL_UNPACK_ALIGNMENT,
    GL_UNSIGNED_BYTE,
    glBegin,
    glBindTexture,
    glBlendFunc,
    glCallList,
    glClear,
    glClearColor,
    glColor3f,
    glColor4f,
    glColorMaterial,
    glDeleteLists,
    glDeleteTextures,
    glDisable,
    glDepthFunc,
    glEnable,
    glEnd,
    glEndList,
    glGenLists,
    glGenTextures,
    glLightfv,
    glLoadIdentity,
    glMaterialf,
    glMaterialfv,
    glMatrixMode,
    glNewList,
    glNormal3fv,
    glOrtho,
    glPixelStorei,
    glPointSize,
    glPopMatrix,
    glPushMatrix,
    glReadPixels,
    glLineWidth,
    glRotatef,
    glScalef,
    glShadeModel,
    glTexCoord2f,
    glTexImage2D,
    glTexParameteri,
    glTranslatef,
    glVertex2f,
    glVertex3f,
    glVertex3fv,
    glViewport,
)
from OpenGL.GLU import gluDeleteQuadric, gluNewQuadric, gluPerspective, gluQuadricTexture, gluSphere
from pygame.locals import DOUBLEBUF, FULLSCREEN, KEYDOWN, K_ESCAPE, MOUSEBUTTONDOWN, MOUSEBUTTONUP, MOUSEMOTION, OPENGL, QUIT

from .paths import ASSETS_DIR
from .procedural_assets import DEEP_SPACE_TEXTURE_FILES, ensure_deep_space_textures
from .three_d import download_3d_object, local_model_path, model_file_ready_for_opengl, resolve_3d_choice


DEFAULT_WIN_W = 1120
DEFAULT_WIN_H = 860
WIN_W = DEFAULT_WIN_W
WIN_H = DEFAULT_WIN_H
AUTO_SPEED = 0.22
MAX_VIEWER_FACES = 520000
BG_COLOR = (0.025, 0.028, 0.045, 1.0)
CATEGORY_COLORS = {
    "asteroid": (0.55, 0.72, 0.86),
    "lunar": (0.72, 0.72, 0.76),
    "stars": (0.90, 0.58, 0.95),
    "planet": (0.38, 0.66, 0.95),
    "galaxy": (0.72, 0.50, 0.95),
    "astronaut": (0.92, 0.90, 0.84),
    "rocket": (0.92, 0.92, 0.88),
    "spacecraft": (0.74, 0.78, 0.84),
    "telescope": (0.63, 0.72, 0.84),
}
PROCEDURAL_FORMAT = "procedural"
TEXTURE_DIR = ASSETS_DIR / "textures"
PLANET_TEXTURES = {
    "sun": "2k_sun.jpg",
    "mercury": "2k_mercury.jpg",
    "venus": "2k_venus_surface.jpg",
    "earth": "2k_earth_daymap.jpg",
    "moon": "2k_moon.jpg",
    "mars": "2k_mars.jpg",
    "jupiter": "2k_jupiter.jpg",
    "saturn": "2k_saturn.jpg",
    "uranus": "2k_uranus.jpg",
    "neptune": "2k_neptune.jpg",
}
SATURN_RING_TEXTURE = "2k_saturn_ring_alpha.png"


def _deep_space_texture_for(item: dict) -> str | None:
    procedure = item.get("procedure")
    if procedure == "nebula":
        return DEEP_SPACE_TEXTURE_FILES["nebula"]
    if procedure == "spiral_galaxy":
        return DEEP_SPACE_TEXTURE_FILES["milky_way" if item["id"] == "milky-way" else "spiral_galaxy"]
    return None


def _as_mesh(loaded) -> trimesh.Trimesh:
    if isinstance(loaded, trimesh.Scene):
        meshes = [geom for geom in loaded.geometry.values() if isinstance(geom, trimesh.Trimesh)]
        if not meshes:
            raise ValueError("No mesh geometry found in 3D scene.")
        return trimesh.util.concatenate(meshes)
    if isinstance(loaded, trimesh.Trimesh):
        return loaded
    raise ValueError(f"Unsupported 3D object type: {type(loaded)!r}")


def _clean_mesh(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    mesh = mesh.copy()
    mesh.remove_unreferenced_vertices()
    if hasattr(mesh, "remove_degenerate_faces"):
        mesh.remove_degenerate_faces()
    elif hasattr(mesh, "nondegenerate_faces"):
        mask = mesh.nondegenerate_faces()
        if len(mask) == len(mesh.faces) and bool(np.any(mask)):
            mesh.update_faces(mask)
            mesh.remove_unreferenced_vertices()
    return mesh


def _load_mesh(path: Path) -> trimesh.Trimesh:
    loaded = trimesh.load(str(path), force="scene" if path.suffix.lower() == ".glb" else None)
    mesh = _as_mesh(loaded)
    return _clean_mesh(mesh)


def _load_meshes(path: Path) -> list[trimesh.Trimesh]:
    loaded = trimesh.load(str(path), force="scene" if path.suffix.lower() == ".glb" else None)
    if isinstance(loaded, trimesh.Scene):
        try:
            meshes = loaded.dump(concatenate=False)
        except Exception:
            meshes = list(loaded.geometry.values())
    else:
        meshes = [loaded]
    cleaned = [_clean_mesh(mesh) for mesh in meshes if isinstance(mesh, trimesh.Trimesh) and len(mesh.faces) > 0]
    if not cleaned:
        raise ValueError("No mesh geometry found in 3D scene.")
    return cleaned


def _normalized_triangles(mesh: trimesh.Trimesh) -> tuple[np.ndarray, np.ndarray]:
    triangles = np.asarray(mesh.triangles, dtype=np.float32)
    normals = np.asarray(mesh.face_normals, dtype=np.float32)
    if len(triangles) == 0:
        raise ValueError("3D mesh has no triangles.")
    if len(triangles) > MAX_VIEWER_FACES:
        step = max(1, len(triangles) // MAX_VIEWER_FACES)
        triangles = triangles[::step][:MAX_VIEWER_FACES]
        normals = normals[::step][:MAX_VIEWER_FACES]

    points = triangles.reshape(-1, 3)
    center = points.mean(axis=0)
    triangles = triangles - center
    radius = float(np.max(np.linalg.norm(triangles.reshape(-1, 3), axis=1)))
    if radius > 0:
        triangles = triangles / radius

    return triangles, normals


def _material_base_color(mesh: trimesh.Trimesh) -> tuple[float, float, float] | None:
    material = getattr(mesh.visual, "material", None)
    base = getattr(material, "baseColorFactor", None) if material is not None else None
    if base is None:
        return None
    values = np.asarray(base, dtype=np.float32).flatten()
    if len(values) < 3:
        return None
    if float(values.max()) > 1.0:
        values = values / 255.0
    rgb = tuple(float(max(0.0, min(1.0, value))) for value in values[:3])
    return rgb


def _is_plain_gray(color: tuple[float, float, float]) -> bool:
    return max(color) - min(color) < 0.045 and 0.25 <= sum(color) / 3.0 <= 0.72


def _lift_color(
    color: tuple[float, float, float],
    *,
    min_luma: float = 0.24,
    boost: float = 1.55,
) -> tuple[float, float, float]:
    """Keep source hue but lift very dark NASA GLB materials for classroom viewing."""
    r, g, b = color
    lifted = [min(1.0, max(0.035, channel * boost)) for channel in (r, g, b)]
    luma = 0.2126 * lifted[0] + 0.7152 * lifted[1] + 0.0722 * lifted[2]
    if luma < min_luma:
        delta = min_luma - luma
        lifted = [min(1.0, channel + delta) for channel in lifted]
    return tuple(float(channel) for channel in lifted)


def _enhanced_mesh_color(
    mesh: trimesh.Trimesh,
    item: dict,
    index: int,
    fallback_color: tuple[float, float, float],
) -> tuple[float, float, float]:
    material = getattr(mesh.visual, "material", None)
    material_name = str(getattr(material, "name", "") or "").lower()
    base_color = _material_base_color(mesh)
    item_id = item["id"]
    if item_id == "asteroid-1999-rq36":
        palette = [
            (0.44, 0.40, 0.35),
            (0.58, 0.54, 0.48),
            (0.34, 0.33, 0.31),
            (0.66, 0.61, 0.52),
        ]
        return palette[index % len(palette)]
    if item_id == "james-webb-space-telescope":
        if any(token in material_name for token in ["black", "blk"]):
            return (0.22, 0.23, 0.28)
        if any(token in material_name for token in ["gold", "mirror", "mirr", "seg"]):
            return (1.0, 0.78, 0.22)
        if any(token in material_name for token in ["pink", "kapton"]):
            return (0.70, 0.40, 0.48)
        if any(token in material_name for token in ["shld", "silver", "silv", "mli"]):
            return _lift_color(base_color or (0.42, 0.40, 0.50), min_luma=0.44, boost=2.40)
        if any(token in material_name for token in ["alum", "lambert"]):
            return (0.78, 0.84, 0.90)
        return _lift_color(base_color or (0.50, 0.54, 0.62), min_luma=0.38, boost=2.00)

    if item_id == "hubble-space-telescope":
        palette = [
            (0.78, 0.84, 0.90),
            (0.18, 0.31, 0.52),
            (0.92, 0.95, 0.98),
            (0.10, 0.13, 0.18),
            (0.95, 0.78, 0.35),
        ]
        if "wfc" in material_name:
            return (0.08, 0.11, 0.16)
        return palette[index % len(palette)]

    if base_color is not None and not _is_plain_gray(base_color):
        if item.get("format", "").lower() == "glb":
            return _lift_color(base_color, min_luma=0.22, boost=1.35)
        return tuple(min(1.0, max(0.03, channel * 1.08)) for channel in base_color)

    if item_id == "astronaut":
        return (0.94, 0.92, 0.84) if index == 0 else (0.98, 0.73, 0.28)
    if item_id == "space-shuttle":
        palette = [
            (0.93, 0.94, 0.91),
            (0.10, 0.12, 0.15),
            (0.78, 0.79, 0.76),
            (0.86, 0.38, 0.12),
            (0.72, 0.08, 0.06),
            (0.58, 0.62, 0.66),
        ]
        return palette[(hash(material_name) + index) % len(palette)]
    if item_id in {"ares-1-rocket", "explorer-jupiter-c-rocket"}:
        palette = [
            (0.95, 0.95, 0.90),
            (0.14, 0.15, 0.17),
            (0.78, 0.10, 0.08),
            (0.90, 0.48, 0.13),
            (0.66, 0.70, 0.74),
        ]
        return palette[(hash(material_name) + index) % len(palette)]
    if item_id == "apollo-lunar-module":
        palette = [
            (0.94, 0.69, 0.18),
            (0.86, 0.86, 0.82),
            (0.08, 0.08, 0.08),
            (0.50, 0.50, 0.48),
            (0.96, 0.88, 0.32),
        ]
        return palette[(hash(material_name) + index) % len(palette)]

    if base_color is not None:
        return _lift_color(base_color, min_luma=0.24, boost=1.55)
    return fallback_color


def _normalized_mesh_parts(
    meshes: list[trimesh.Trimesh],
    item: dict,
    fallback_color: tuple[float, float, float],
) -> list[tuple[np.ndarray, np.ndarray, tuple[float, float, float]]]:
    raw_parts: list[tuple[np.ndarray, np.ndarray, tuple[float, float, float]]] = []
    point_sets: list[np.ndarray] = []
    total_faces = sum(len(mesh.faces) for mesh in meshes)
    step = max(1, int(math.ceil(total_faces / MAX_VIEWER_FACES)))
    for index, mesh in enumerate(meshes):
        triangles = np.asarray(mesh.triangles, dtype=np.float32)
        normals = np.asarray(mesh.face_normals, dtype=np.float32)
        if len(triangles) == 0:
            continue
        triangles = triangles[::step]
        normals = normals[::step]
        raw_parts.append((triangles, normals, _enhanced_mesh_color(mesh, item, index, fallback_color)))
        point_sets.append(triangles.reshape(-1, 3))
    if not raw_parts:
        raise ValueError("3D mesh has no triangles.")

    points = np.vstack(point_sets)
    center = points.mean(axis=0)
    radius = float(np.max(np.linalg.norm(points - center, axis=1)))
    if radius <= 0:
        radius = 1.0
    return [((triangles - center) / radius, normals, color) for triangles, normals, color in raw_parts]


def _build_mesh_display_list(
    triangles: np.ndarray,
    normals: np.ndarray,
    color: tuple[float, float, float],
) -> int:
    return _build_mesh_parts_display_list([(triangles, normals, color)])


def _build_mesh_parts_display_list(
    parts: list[tuple[np.ndarray, np.ndarray, tuple[float, float, float]]],
    *,
    material_boost: float = 1.0,
) -> int:
    display_list = glGenLists(1)
    glNewList(display_list, GL_COMPILE)
    for triangles, normals, color in parts:
        glColor3f(*color)
        ambient = [min(1.0, channel * 0.70 * material_boost + 0.06) for channel in color]
        diffuse = [min(1.0, channel * material_boost) for channel in color]
        glMaterialfv(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE, [diffuse[0], diffuse[1], diffuse[2], 1.0])
        glMaterialfv(GL_FRONT_AND_BACK, GL_AMBIENT, [ambient[0], ambient[1], ambient[2], 1.0])
        glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, [0.42, 0.44, 0.48, 1.0])
        glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, 58.0)
        glBegin(GL_TRIANGLES)
        for tri, normal in zip(triangles, normals):
            glNormal3fv(normal)
            glVertex3fv(tri[0])
            glVertex3fv(tri[1])
            glVertex3fv(tri[2])
        glEnd()
    glEndList()
    return display_list


def _draw_circle(radius: float, y: float = 0.0, segments: int = 160, color: tuple[float, float, float] = (0.45, 0.55, 0.72)) -> None:
    glColor3f(*color)
    glBegin(GL_LINE_LOOP)
    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        glVertex3f(math.cos(angle) * radius, y, math.sin(angle) * radius)
    glEnd()


def _draw_sphere(quad, radius: float, color: tuple[float, float, float], x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
    glColor3f(*color)
    glPushMatrix()
    glTranslatef(x, y, z)
    gluSphere(quad, radius, 48, 32)
    glPopMatrix()


def _load_texture_file(filename: str) -> int | None:
    path = TEXTURE_DIR / filename
    if not path.exists():
        return None

    image = Image.open(path)
    mode = "RGBA" if image.mode in {"RGBA", "LA"} or path.suffix.lower() == ".png" else "RGB"
    image = image.convert(mode).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    width, height = image.size
    gl_format = GL_RGBA if mode == "RGBA" else GL_RGB

    texture = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glTexImage2D(GL_TEXTURE_2D, 0, gl_format, width, height, 0, gl_format, GL_UNSIGNED_BYTE, image.tobytes())
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    return texture


def _draw_textured_sphere(
    quad,
    radius: float,
    texture: int | None,
    fallback_color: tuple[float, float, float],
    x: float = 0.0,
    y: float = 0.0,
    z: float = 0.0,
    *,
    self_lit: bool = False,
    slices: int = 96,
    stacks: int = 48,
    alpha: float = 1.0,
) -> None:
    if texture is None:
        _draw_sphere(quad, radius, fallback_color, x, y, z)
        return

    glPushMatrix()
    glTranslatef(x, y, z)
    if self_lit:
        glDisable(GL_LIGHTING)
    if alpha < 1.0:
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, texture)
    glColor4f(1.0, 1.0, 1.0, alpha)
    gluQuadricTexture(quad, True)
    gluSphere(quad, radius, slices, stacks)
    gluQuadricTexture(quad, False)
    glDisable(GL_TEXTURE_2D)
    if alpha < 1.0:
        glDisable(GL_BLEND)
    if self_lit:
        glEnable(GL_LIGHTING)
    glPopMatrix()


def _draw_textured_ring(texture: int | None, inner: float, outer: float, color: tuple[float, float, float] = (0.95, 0.86, 0.64)) -> None:
    glDisable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glColor4f(*color, 0.92)
    if texture is not None:
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, texture)

    glBegin(GL_TRIANGLE_STRIP)
    segments = 192
    for i in range(segments + 1):
        a = 2.0 * math.pi * i / segments
        c = math.cos(a)
        s = math.sin(a)
        u = i / segments
        glTexCoord2f(u, 0.0)
        glVertex3f(inner * c, 0.0, inner * s)
        glTexCoord2f(u, 1.0)
        glVertex3f(outer * c, 0.0, outer * s)
    glEnd()

    if texture is not None:
        glDisable(GL_TEXTURE_2D)
    glDisable(GL_BLEND)
    glEnable(GL_LIGHTING)


def _draw_textured_plane(
    texture: int | None,
    width: float,
    height: float,
    *,
    z: float = -0.02,
    alpha: float = 1.0,
    additive: bool = True,
) -> None:
    if texture is None:
        return
    glDisable(GL_LIGHTING)
    glDisable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE if additive else GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, texture)
    glColor4f(1.0, 1.0, 1.0, alpha)
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0); glVertex3f(-width / 2, -height / 2, z)
    glTexCoord2f(1, 0); glVertex3f(width / 2, -height / 2, z)
    glTexCoord2f(1, 1); glVertex3f(width / 2, height / 2, z)
    glTexCoord2f(0, 1); glVertex3f(-width / 2, height / 2, z)
    glEnd()
    glDisable(GL_TEXTURE_2D)
    glDisable(GL_BLEND)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)


def _draw_surface_points(
    seed: int,
    radius: float,
    count: int,
    palette: list[tuple[float, float, float]],
    size: float = 2.4,
) -> None:
    glDisable(GL_LIGHTING)
    glPointSize(size)
    glBegin(GL_POINTS)
    for i in range(count):
        a = (i * 2.399963 + seed * 0.37) % (math.pi * 2)
        y = -0.92 + 1.84 * (((i * 37 + seed * 71) % 997) / 996.0)
        ring = math.sqrt(max(0.0, 1.0 - y * y))
        wobble = 1.0 + 0.015 * math.sin(i * 12.13 + seed)
        color = palette[(i + seed) % len(palette)]
        glColor3f(*color)
        glVertex3f(math.cos(a) * ring * radius * wobble, y * radius * wobble, math.sin(a) * ring * radius * wobble)
    glEnd()
    glEnable(GL_LIGHTING)


def _draw_atmosphere(radius: float, color: tuple[float, float, float], rings: int = 4) -> None:
    glDisable(GL_LIGHTING)
    glLineWidth(1.5)
    for i in range(rings):
        _draw_circle(radius + i * 0.035, color=color)
    glEnable(GL_LIGHTING)


def _draw_starfield(count: int = 900, radius: float = 7.4, seed: int = 17) -> None:
    glDisable(GL_LIGHTING)
    glPointSize(1.7)
    glBegin(GL_POINTS)
    for i in range(count):
        a = (i * 2.399963 + seed * 0.071) % (2.0 * math.pi)
        h = -1.0 + 2.0 * (((i * 73 + seed * 131) % 1009) / 1008.0)
        ring = math.sqrt(max(0.0, 1.0 - h * h))
        r = radius * (0.72 + ((i * 37) % 100) / 360.0)
        sparkle = 0.72 + ((i * 29) % 30) / 100.0
        glColor3f(sparkle, sparkle, 1.0)
        glVertex3f(math.cos(a) * ring * r, h * r * 0.62, math.sin(a) * ring * r)
    glEnd()
    glEnable(GL_LIGHTING)


def _draw_label_3d(
    text: str,
    x: float,
    y: float,
    z: float,
    font: pygame.font.Font,
    *,
    scale: float = 0.0034,
    color: tuple[int, int, int] = (248, 250, 252),
) -> None:
    texture, width, height = _surface_to_texture(font.render(text, True, color))
    w = width * scale
    h = height * scale
    glDisable(GL_LIGHTING)
    glDisable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_TEXTURE_2D)
    glColor4f(1, 1, 1, 1)
    glBindTexture(GL_TEXTURE_2D, texture)
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0); glVertex3f(x - w / 2, y, z)
    glTexCoord2f(1, 0); glVertex3f(x + w / 2, y, z)
    glTexCoord2f(1, 1); glVertex3f(x + w / 2, y + h, z)
    glTexCoord2f(0, 1); glVertex3f(x - w / 2, y + h, z)
    glEnd()
    glDisable(GL_TEXTURE_2D)
    glDisable(GL_BLEND)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)


def _draw_warp_grid() -> None:
    glDisable(GL_LIGHTING)
    glLineWidth(1.1)
    glColor3f(0.35, 0.55, 0.72)
    span = 3.8
    steps = 34
    for axis in range(2):
        for line in np.linspace(-span, span, 19):
            glBegin(GL_LINE_STRIP)
            for i in range(steps + 1):
                t = -span + 2 * span * i / steps
                x, z = (line, t) if axis == 0 else (t, line)
                r2 = x * x + z * z
                y = -0.78 - 0.50 * math.exp(-r2 / 1.05)
                glVertex3f(x, y, z)
            glEnd()
    glEnable(GL_LIGHTING)


def _draw_ellipse_loop(
    radius_x: float,
    radius_z: float,
    *,
    y: float = 0.0,
    segments: int = 240,
    color: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
) -> None:
    glColor4f(*color)
    glBegin(GL_LINE_LOOP)
    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        glVertex3f(math.cos(angle) * radius_x, y, math.sin(angle) * radius_z)
    glEnd()


def _draw_glowing_spiral_galaxy(item: dict, quad, texture: int | None) -> None:
    _draw_starfield(count=760, radius=5.7, seed=73)
    label_font = pygame.font.SysFont("segoeui", 17, bold=True)
    milky_way = item["id"] == "milky-way"
    if texture is not None:
        _draw_textured_plane(texture, 4.65, 4.65, z=-0.08, alpha=1.0, additive=True)
        _draw_sphere(quad, 0.12, (1.0, 0.82, 0.42), 0.0, 0.0, 0.05)
        if milky_way:
            _draw_label_3d("Galactic Center", 0.0, 0.62, 0.08, label_font, scale=0.0054, color=(255, 238, 178))
            _draw_label_3d("Sun neighborhood", 0.88, -0.68, 0.08, label_font, scale=0.0048, color=(255, 245, 157))
            _draw_label_3d("Spiral arms", -1.36, 0.92, 0.08, label_font, scale=0.0047)
        else:
            _draw_label_3d("Bright core", 0.0, 0.62, 0.08, label_font, scale=0.0054, color=(255, 238, 178))
            _draw_label_3d("Spiral arms", 1.26, 0.72, 0.08, label_font, scale=0.0048)
        return

    glDisable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glLineWidth(1.0)
    for radius in [0.72, 1.22, 1.72, 2.22, 2.72]:
        _draw_ellipse_loop(radius, radius * 0.72, color=(0.35, 0.48, 0.78, 0.35))

    glLineWidth(5.0)
    for arm in range(4):
        glBegin(GL_LINE_STRIP)
        for i in range(185):
            t = i / 18.0
            radius = 0.18 + t * 0.245
            angle = t * 0.78 + arm * math.pi / 2.0
            lift = math.sin(t * 1.4 + arm) * 0.025
            if arm % 2 == 0:
                glColor4f(0.62, 0.78, 1.0, 0.58)
            else:
                glColor4f(1.0, 0.78, 0.92, 0.48)
            glVertex3f(math.cos(angle) * radius, lift, math.sin(angle) * radius * 0.72)
        glEnd()

    glPointSize(2.4)
    glBegin(GL_POINTS)
    for i in range(3200):
        arm = i % 4
        t = (i % 800) / 58.0
        radius = 0.20 + t * 0.18
        angle = t * 0.82 + arm * math.pi / 2.0
        jitter = 0.055 * math.sin(i * 12.9898) + 0.025 * math.sin(i * 2.37)
        y = math.sin(i * 0.37) * 0.045
        blue = 0.70 + (i % 11) * 0.025
        if i % 9 == 0:
            glColor4f(1.0, 0.84, 0.58, 0.86)
        elif i % 5 == 0:
            glColor4f(0.95, 0.62, 1.0, 0.82)
        else:
            glColor4f(0.55, blue, 1.0, 0.78)
        glVertex3f(math.cos(angle) * (radius + jitter), y, math.sin(angle) * (radius + jitter) * 0.72)
    glEnd()

    glLineWidth(8.0)
    glBegin(GL_LINES)
    glColor4f(1.0, 0.78, 0.45, 0.85)
    glVertex3f(-0.55, 0.01, -0.05)
    glVertex3f(0.55, 0.01, 0.05)
    glEnd()

    glDisable(GL_BLEND)
    glEnable(GL_LIGHTING)
    _draw_sphere(quad, 0.28, (1.0, 0.84, 0.48))
    glDisable(GL_LIGHTING)
    glEnable(GL_BLEND)

    if milky_way:
        _draw_label_3d("Galactic Center", 0.0, 0.36, 0.02, label_font, scale=0.0054, color=(255, 238, 178))
        _draw_label_3d("Perseus Arm", -1.35, 0.20, -1.12, label_font, scale=0.0047)
        _draw_label_3d("Orion Spur + Sun", 1.42, 0.18, 0.72, label_font, scale=0.0047, color=(255, 245, 157))
        _draw_label_3d("Scutum-Centaurus Arm", -1.65, 0.15, 0.94, label_font, scale=0.0044)
    else:
        _draw_label_3d("Bright core", 0.0, 0.36, 0.02, label_font, scale=0.0054, color=(255, 238, 178))
        _draw_label_3d("Spiral arms", 1.55, 0.18, 0.82, label_font, scale=0.0048)

    glDisable(GL_BLEND)
    glEnable(GL_LIGHTING)


def _draw_helix_nebula_scene(quad, texture: int | None, eye_texture: int | None = None) -> None:
    _draw_starfield(count=420, radius=7.2, seed=91)

    def projected_texture_shell(
        rx: float,
        ry: float,
        rz: float,
        *,
        alpha: float,
        segments: int = 144,
        stacks: int = 72,
    ) -> None:
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        if texture is not None:
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, texture)
            glColor4f(1.0, 1.0, 1.0, alpha)
        else:
            glColor4f(1.0, 0.42, 0.18, alpha)
        for stack in range(stacks):
            phi0 = -math.pi / 2.0 + math.pi * stack / stacks
            phi1 = -math.pi / 2.0 + math.pi * (stack + 1) / stacks
            glBegin(GL_TRIANGLE_STRIP)
            for i in range(segments + 1):
                theta = 2.0 * math.pi * i / segments
                for phi in (phi1, phi0):
                    unit_x = math.cos(phi) * math.cos(theta)
                    unit_y = math.sin(phi)
                    unit_z = math.cos(phi) * math.sin(theta)
                    # Project the reference image onto a curved shell while
                    # keeping the nebula dense during rotation.
                    u = 0.5 + 0.5 * unit_x
                    v = 0.5 + 0.5 * unit_y
                    glTexCoord2f(u, v)
                    glVertex3f(unit_x * rx, unit_y * ry, unit_z * rz)
            glEnd()
        if texture is not None:
            glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)

    def glow_ellipsoid(
        rx: float,
        ry: float,
        rz: float,
        color: tuple[float, float, float],
        alpha: float,
        *,
        slices: int = 96,
        stacks: int = 48,
    ) -> None:
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glColor4f(color[0], color[1], color[2], alpha)
        glPushMatrix()
        glScalef(rx, ry, rz)
        gluSphere(quad, 1.0, slices, stacks)
        glPopMatrix()
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)

    def rim_ring(radius_x: float, radius_y: float, color: tuple[float, float, float, float], width: float) -> None:
        glDisable(GL_LIGHTING)
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glLineWidth(width)
        glColor4f(*color)
        glBegin(GL_LINE_LOOP)
        for i in range(260):
            a = 2.0 * math.pi * i / 260
            glVertex3f(math.cos(a) * radius_x, math.sin(a) * radius_y, 0.035)
        glEnd()
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)

    def fine_speckles(count: int = 120) -> None:
        glDisable(GL_LIGHTING)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glPointSize(1.8)
        glBegin(GL_POINTS)
        for i in range(count):
            value = math.sin(i * 127.1 + 19.7) * 43758.5453
            a = (value - math.floor(value)) * math.pi * 2.0
            value2 = math.sin(i * 311.7 + 3.4) * 19341.881
            h = -0.70 + (value2 - math.floor(value2)) * 1.40
            r = 1.14 + ((i * 37) % 100) / 125.0
            if i % 7 == 0:
                glColor4f(1.0, 0.90, 0.78, 0.50)
            else:
                glColor4f(0.75, 0.90, 1.0, 0.24)
            glVertex3f(math.cos(a) * r, h * 0.88, math.sin(a) * r * 0.72)
        glEnd()
        glDisable(GL_BLEND)
        glEnable(GL_LIGHTING)

    glPushMatrix()
    # A near-spherical 3D shell keeps the reference-image "eye" silhouette
    # stable while still allowing the viewer to rotate around a real object.
    glRotatef(-7.0, 0.0, 1.0, 0.0)
    glRotatef(6.0, 1.0, 0.0, 0.0)

    glow_ellipsoid(1.68, 1.36, 1.12, (0.22, 0.018, 0.020), 0.015)
    projected_texture_shell(1.46, 1.24, 1.02, alpha=1.0)
    glow_ellipsoid(1.03, 0.88, 0.76, (1.0, 0.58, 0.20), 0.018, slices=112, stacks=56)
    glow_ellipsoid(0.84, 0.73, 0.64, (1.0, 0.88, 0.56), 0.012, slices=112, stacks=56)
    fine_speckles()

    # Central blue "eye" sphere and soft rim, drawn last to preserve the crisp
    # circular center seen in the reference image.
    glow_ellipsoid(0.58, 0.58, 0.58, (0.00, 0.42, 1.0), 0.18, slices=96, stacks=48)
    glow_ellipsoid(0.50, 0.50, 0.50, (0.40, 0.86, 1.0), 0.10, slices=96, stacks=48)
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_BLEND)
    _draw_textured_sphere(
        quad,
        0.455,
        eye_texture,
        (0.14, 0.54, 0.66),
        0.0,
        0.0,
        0.055,
        self_lit=True,
        slices=128,
        stacks=64,
        alpha=0.86,
    )
    rim_ring(0.488, 0.488, (0.80, 0.98, 1.0, 0.58), 1.3)
    rim_ring(0.525, 0.525, (0.05, 0.58, 1.0, 0.12), 2.3)
    glEnable(GL_DEPTH_TEST)

    glPopMatrix()


def _draw_rock(quad, x: float, y: float, z: float, size: float, color: tuple[float, float, float], seed: int) -> None:
    glDisable(GL_LIGHTING)
    glDisable(GL_COLOR_MATERIAL)
    glColor3f(color[0], color[1], color[2])
    glPushMatrix()
    glTranslatef(x, y, z)
    glRotatef((seed * 37) % 360, 1, 0, 0)
    glRotatef((seed * 71) % 360, 0, 1, 0)
    glScalef(size * (1.25 + (seed % 5) * 0.08), size * (0.72 + (seed % 3) * 0.10), size * (0.95 + (seed % 7) * 0.05))
    gluSphere(quad, 1.0, 12, 8)
    glPopMatrix()
    glEnable(GL_COLOR_MATERIAL)
    glEnable(GL_LIGHTING)


def _draw_asteroid_belt_scene(quad) -> None:
    _draw_starfield(count=460, radius=5.7, seed=111)
    glDisable(GL_LIGHTING)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glLineWidth(0.8)
    for radius in [1.18, 1.55, 1.92, 2.30, 2.68]:
        _draw_ellipse_loop(radius, radius * 0.43, color=(0.33, 0.42, 0.55, 0.18))

    # The original belt read best as a raw imported field: many tiny,
    # unpainted asteroid points with perspective depth. Avoid large shaded
    # rocks here; they made the belt look like cartoon boulders instead of an
    # asteroid stream.
    glDisable(GL_TEXTURE_2D)
    for point_size, count, alpha, radius_jitter in [
        (1.6, 900, 0.72, 0.08),
        (2.3, 310, 0.86, 0.055),
        (3.0, 90, 0.92, 0.035),
    ]:
        glPointSize(point_size)
        glBegin(GL_POINTS)
        for i in range(count):
            seed = i + int(point_size * 1000)
            angle = seed * 2.399963 + math.sin(seed * 0.041) * 0.065
            lane = ((seed * 37) % 1000) / 1000.0
            radius = 1.14 + lane * 1.74 + math.sin(seed * 0.19) * radius_jitter
            x = math.cos(angle) * radius
            z = math.sin(angle) * radius * 0.43
            y = math.sin(seed * 0.73) * 0.080 + math.cos(seed * 0.31) * 0.030
            shade = 0.47 + ((seed * 29) % 100) / 250.0
            glColor4f(shade, shade, shade * 0.96, alpha)
            glVertex3f(x, y, z)
        glEnd()

    # A few tiny near-field pebbles give parallax without returning to the
    # oversized colored-boulder look.
    pebble_palette = [(0.72, 0.72, 0.70), (0.56, 0.56, 0.54), (0.42, 0.42, 0.40)]
    for i in range(26):
        angle = i * 2.399963 + 0.18
        lane = ((i * 41) % 100) / 100.0
        radius = 1.20 + lane * 1.60
        x = math.cos(angle) * radius
        z = math.sin(angle) * radius * 0.43
        y = math.sin(i * 0.91) * 0.07
        size = 0.010 + ((i * 23) % 18) / 1200.0
        _draw_rock(quad, x, y, z, size, pebble_palette[i % len(pebble_palette)], i + 900)

    glPointSize(1.0)
    glDisable(GL_BLEND)
    glEnable(GL_LIGHTING)


def _draw_planet_details(item: dict, procedure: str, quad, base_color: tuple[float, float, float]) -> None:
    item_id = item["id"]
    if item_id == "mercury":
        _draw_surface_points(11, 0.935, 260, [(0.42, 0.40, 0.36), (0.72, 0.69, 0.62), (0.30, 0.29, 0.27)], 2.8)
    elif item_id == "venus":
        _draw_surface_points(19, 0.94, 360, [(1.0, 0.82, 0.48), (0.92, 0.66, 0.32), (1.0, 0.92, 0.68)], 2.5)
        for y in [-0.45, -0.22, 0.0, 0.23, 0.48]:
            _draw_circle(math.sqrt(max(0.01, 0.92 * 0.92 - y * y)), y, color=(1.0, 0.86, 0.56))
    elif item_id == "mars":
        _draw_surface_points(23, 0.94, 360, [(0.96, 0.42, 0.22), (0.55, 0.16, 0.10), (0.98, 0.62, 0.34)], 2.7)
        _draw_sphere(quad, 0.10, (0.95, 0.86, 0.78), 0.02, 0.88, 0.20)
    elif item_id in {"uranus", "neptune"}:
        _draw_surface_points(31 if item_id == "uranus" else 37, 0.94, 180, [base_color, (0.72, 0.95, 1.0), (0.15, 0.24, 0.74)], 2.2)
        _draw_atmosphere(0.98, (0.55, 0.80, 1.0), rings=3)
    elif procedure == "earth":
        for x, y, z, r in [(-0.20, 0.25, 0.82, 0.16), (0.35, -0.12, 0.78, 0.12), (-0.46, -0.22, 0.70, 0.10), (0.15, 0.48, 0.72, 0.08)]:
            _draw_sphere(quad, r, (0.18, 0.72, 0.34), x, y, z)
        _draw_surface_points(41, 0.965, 140, [(0.90, 0.96, 1.0), (0.78, 0.90, 1.0)], 2.0)
        _draw_atmosphere(0.99, (0.42, 0.72, 1.0), rings=3)
    elif procedure == "moon":
        _draw_surface_points(43, 0.94, 300, [(0.54, 0.54, 0.56), (0.82, 0.82, 0.80), (0.35, 0.35, 0.36)], 2.5)
    elif procedure == "striped_planet":
        _draw_surface_points(53, 0.94, 260, [(0.88, 0.66, 0.46), (0.55, 0.32, 0.20), (0.98, 0.86, 0.62)], 2.2)
        glDisable(GL_LIGHTING)
        glLineWidth(2.0)
        for y, color in [(-0.42, (0.60, 0.36, 0.22)), (-0.18, (0.95, 0.82, 0.62)), (0.08, (0.65, 0.42, 0.26)), (0.34, (0.96, 0.86, 0.68))]:
            _draw_circle(math.sqrt(max(0.01, 0.92 * 0.92 - y * y)), y, color=color)
        glEnable(GL_LIGHTING)
        _draw_sphere(quad, 0.09, (0.78, 0.25, 0.15), 0.54, -0.20, 0.72)
    elif procedure == "ringed_planet":
        _draw_surface_points(59, 0.94, 220, [(0.92, 0.78, 0.48), (0.66, 0.50, 0.32), (0.98, 0.88, 0.58)], 2.1)
        glDisable(GL_LIGHTING)
        glLineWidth(3.0)
        glPushMatrix()
        glRotatef(72, 1, 0, 0)
        for radius, color in [(1.25, (0.88, 0.78, 0.56)), (1.45, (0.72, 0.64, 0.48)), (1.68, (0.90, 0.82, 0.62))]:
                _draw_circle(radius, color=color)
        glPopMatrix()
        glEnable(GL_LIGHTING)


def _load_scene_textures(item: dict) -> dict[str, int | None]:
    deep_space_texture = _deep_space_texture_for(item)
    if deep_space_texture:
        ensure_deep_space_textures(TEXTURE_DIR)
    filenames: set[str] = set()
    item_id = item["id"]
    if texture := item.get("texture"):
        filenames.add(texture)
    if deep_space_texture:
        filenames.add(deep_space_texture)
    if item.get("procedure") == "nebula":
        filenames.add(DEEP_SPACE_TEXTURE_FILES["nebula_eye"])
    if item_id in PLANET_TEXTURES:
        filenames.add(PLANET_TEXTURES[item_id])
    if item.get("procedure") == "solar_system":
        filenames.update(PLANET_TEXTURES.values())
        filenames.add(SATURN_RING_TEXTURE)
    if item_id == "saturn" or item.get("procedure") == "ringed_planet":
        filenames.add(SATURN_RING_TEXTURE)
    return {filename: _load_texture_file(filename) for filename in sorted(filenames)}


def _build_procedural_display_list(item: dict) -> int:
    procedure = item.get("procedure", "planet")
    color = tuple(item.get("color", CATEGORY_COLORS.get(item["category"], (0.55, 0.72, 0.92))))
    textures = _load_scene_textures(item)
    texture_file = item.get("texture") or PLANET_TEXTURES.get(item["id"])
    object_texture = textures.get(texture_file) if texture_file else None
    deep_space_texture_file = _deep_space_texture_for(item)
    deep_space_texture = textures.get(deep_space_texture_file) if deep_space_texture_file else None
    nebula_eye_texture = textures.get(DEEP_SPACE_TEXTURE_FILES["nebula_eye"]) if procedure == "nebula" else None
    ring_texture = textures.get(SATURN_RING_TEXTURE)
    display_list = glGenLists(1)
    quad = gluNewQuadric()
    glNewList(display_list, GL_COMPILE)

    if procedure in {"planet", "earth", "moon", "striped_planet", "ringed_planet"}:
        _draw_starfield(count=520, radius=4.8, seed=23)
        _draw_textured_sphere(quad, 0.92, object_texture, color)
        if object_texture is None:
            _draw_planet_details(item, procedure, quad, color)
        elif item["id"] == "saturn" or procedure == "ringed_planet":
            glPushMatrix()
            glRotatef(72, 1, 0, 0)
            _draw_textured_ring(ring_texture, 1.08, 1.72)
            glPopMatrix()
    elif procedure == "sun":
        _draw_starfield(count=580, radius=5.2, seed=31)
        _draw_textured_sphere(quad, 1.05, object_texture, (1.0, 0.72, 0.16), self_lit=True)
        glDisable(GL_LIGHTING)
        glPointSize(3.0)
        glBegin(GL_POINTS)
        for i in range(160):
            a = i * 2.399963
            r = 1.15 + (i % 17) * 0.018
            glColor3f(1.0, 0.45 + (i % 5) * 0.07, 0.05)
            glVertex3f(math.cos(a) * r, math.sin(a * 1.7) * 0.34, math.sin(a) * r)
        glEnd()
        glEnable(GL_LIGHTING)
    elif procedure == "solar_system":
        _draw_starfield(count=1200, radius=7.8, seed=41)
        label_font = pygame.font.SysFont("segoeui", 19, bold=True)
        planets = [
            ("Mercury", "mercury", 0.76, 0.060, (0.62, 0.58, 0.52), 0.20),
            ("Venus", "venus", 1.05, 0.088, (0.95, 0.72, 0.38), 0.92),
            ("Earth", "earth", 1.38, 0.096, (0.20, 0.48, 0.95), 1.62),
            ("Mars", "mars", 1.72, 0.078, (0.86, 0.34, 0.20), 2.34),
            ("Jupiter", "jupiter", 2.38, 0.220, (0.86, 0.66, 0.46), 2.95),
            ("Saturn", "saturn", 3.10, 0.190, (0.92, 0.78, 0.48), 3.68),
            ("Uranus", "uranus", 3.76, 0.140, (0.50, 0.86, 0.88), 4.48),
            ("Neptune", "neptune", 4.40, 0.140, (0.20, 0.36, 0.90), 5.20),
        ]
        _draw_textured_sphere(quad, 0.25, textures.get(PLANET_TEXTURES["sun"]), (1.0, 0.70, 0.12), self_lit=True, slices=72, stacks=36)
        _draw_label_3d("Sun", 0.0, 0.42, 0.0, label_font, scale=0.0062, color=(255, 237, 145))
        glDisable(GL_LIGHTING)
        glLineWidth(1.05)
        for _name, _key, orbit, _size, _planet_color, _angle in planets:
            _draw_circle(orbit, color=(0.24, 0.36, 0.58))
        glEnable(GL_LIGHTING)
        for name, key, orbit, size, planet_color, a in planets:
            x = math.cos(a) * orbit
            z = math.sin(a) * orbit
            _draw_textured_sphere(quad, size, textures.get(PLANET_TEXTURES[key]), planet_color, x, 0.0, z, slices=64, stacks=32)
            if name == "Saturn":
                glPushMatrix()
                glTranslatef(x, 0.0, z)
                glRotatef(72, 1, 0, 0)
                _draw_textured_ring(ring_texture, size * 1.45, size * 2.35)
                glPopMatrix()
            _draw_label_3d(name, x, size + 0.18, z, label_font, scale=0.0056)
    elif procedure in {"spiral_galaxy", "nebula", "asteroid_belt"}:
        if procedure == "spiral_galaxy":
            _draw_glowing_spiral_galaxy(item, quad, deep_space_texture)
        elif procedure == "nebula":
            _draw_helix_nebula_scene(quad, deep_space_texture, nebula_eye_texture)
        else:
            _draw_asteroid_belt_scene(quad)
    else:
        _draw_sphere(quad, 0.92, color)

    glEndList()
    gluDeleteQuadric(quad)
    return display_list


def _viewer_defaults(item: dict) -> tuple[float, float, float, float]:
    if item["id"] == "james-webb-space-telescope":
        return -22.0, 26.0, -4.15, 1.95
    if item["id"] == "hubble-space-telescope":
        return -8.0, 28.0, -4.25, 1.85
    if item["id"] == "explorer-jupiter-c-rocket":
        return 0.0, 22.0, -7.8, 2.05
    if item["category"] == "rocket":
        return 0.0, 22.0, -4.3, 3.15
    procedure = item.get("procedure")
    if procedure == "solar_system":
        return -18.0, 28.0, -8.8, 1.0
    if procedure == "spiral_galaxy":
        return 0.0, 0.0, -5.2, 1.55
    if procedure == "nebula":
        return 0.0, 0.0, -6.4, 1.18
    if procedure == "asteroid_belt":
        return -24.0, 18.0, -5.8, 1.65
    return -10.0, 25.0, -4.6, 1.75


def _configure_gl(width: int | None = None, height: int | None = None) -> None:
    width = width or WIN_W
    height = height or WIN_H
    glViewport(0, 0, width, height)
    glEnable(GL_DEPTH_TEST)
    glDepthFunc(GL_LEQUAL)
    glShadeModel(GL_SMOOTH)
    glEnable(GL_LIGHTING)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glEnable(GL_LIGHT0)
    glLightfv(GL_LIGHT0, GL_POSITION, [4.8, 5.6, 6.8, 0.0])
    glLightfv(GL_LIGHT0, GL_DIFFUSE, [1.0, 1.0, 1.0, 1.0])
    glLightfv(GL_LIGHT0, GL_AMBIENT, [0.34, 0.35, 0.40, 1.0])
    glLightfv(GL_LIGHT0, GL_SPECULAR, [0.90, 0.90, 0.96, 1.0])
    glEnable(GL_LIGHT1)
    glLightfv(GL_LIGHT1, GL_POSITION, [-5.0, 2.8, -5.2, 0.0])
    glLightfv(GL_LIGHT1, GL_DIFFUSE, [0.58, 0.66, 0.78, 1.0])
    glLightfv(GL_LIGHT1, GL_AMBIENT, [0.12, 0.13, 0.16, 1.0])
    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, [0.38, 0.42, 0.48, 1.0])
    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, 54.0)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(42.0, width / max(1, height), 0.1, 100.0)
    glMatrixMode(GL_MODELVIEW)


def _surface_to_texture(surface: pygame.Surface) -> tuple[int, int, int]:
    data = pygame.image.tostring(surface, "RGBA", True)
    width, height = surface.get_size()
    texture = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0, GL_RGBA, GL_UNSIGNED_BYTE, data)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    return texture, width, height


def _text_texture(font: pygame.font.Font, text: str, color: tuple[int, int, int]) -> tuple[int, int, int, int, int]:
    texture, width, height = _surface_to_texture(font.render(text, True, color))
    return texture, width, height, 0, 0


def _draw_texture(texture: int, width: int, height: int, x: int, y: int) -> None:
    glBindTexture(GL_TEXTURE_2D, texture)
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0)
    glVertex2f(x, y)
    glTexCoord2f(1, 0)
    glVertex2f(x + width, y)
    glTexCoord2f(1, 1)
    glVertex2f(x + width, y + height)
    glTexCoord2f(0, 1)
    glVertex2f(x, y + height)
    glEnd()


def _build_overlay(item: dict, fullscreen_enabled: bool = False) -> list[tuple[int, int, int, int, int]]:
    title_font = pygame.font.SysFont("consolas", 22, bold=True)
    body_font = pygame.font.SysFont("consolas", 15)
    fullscreen_label = "on" if fullscreen_enabled else "off"
    entries = [
        (*_text_texture(title_font, f"AstroAccess 3D | {item['title']}", (248, 250, 252))[:3], 18, WIN_H - 42),
        (
            *_text_texture(
                body_font,
                f"category: {item['category']} | format: {item['format']} | source-backed object",
                (191, 219, 254),
            )[:3],
            20,
            WIN_H - 70,
        ),
        (
            *_text_texture(
                body_font,
                f"drag: rotate | wheel: zoom | SPACE: spin | R: reset | F11: fullscreen {fullscreen_label} | Q/ESC: close",
                (226, 232, 240),
            )[:3],
            20,
            34,
        ),
        (*_text_texture(body_font, f"Attribution: {item['attribution']}", (226, 232, 240))[:3], 20, 12),
    ]
    return entries


def _draw_overlay(overlay: list[tuple[int, int, int, int, int]]) -> None:
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, WIN_W, 0, WIN_H, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glDisable(GL_LIGHTING)
    glDisable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_TEXTURE_2D)
    glColor4f(1, 1, 1, 1)
    for texture, width, height, x, y in overlay:
        _draw_texture(texture, width, height, x, y)
    glDisable(GL_TEXTURE_2D)
    glDisable(GL_BLEND)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()


def _set_viewer_window(item: dict, fullscreen: bool) -> tuple[int, int]:
    global WIN_W, WIN_H
    flags = DOUBLEBUF | OPENGL
    size = (DEFAULT_WIN_W, DEFAULT_WIN_H)
    if fullscreen:
        info = pygame.display.Info()
        size = (max(1024, int(info.current_w)), max(768, int(info.current_h)))
        flags |= FULLSCREEN
    surface = pygame.display.set_mode(size, flags)
    WIN_W, WIN_H = surface.get_size()
    pygame.display.set_caption(f"AstroAccess 3D - {item['title']}")
    _configure_gl(WIN_W, WIN_H)
    return WIN_W, WIN_H


def _capture_current_frame(output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data = glReadPixels(0, 0, WIN_W, WIN_H, GL_RGBA, GL_UNSIGNED_BYTE)
    image = Image.frombytes("RGBA", (WIN_W, WIN_H), data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    image.save(output_path)
    return output_path


def open_local_3d_viewer(
    choice: str,
    *,
    fullscreen: bool = False,
    screenshot_path: Path | None = None,
    max_frames: int | None = None,
) -> Path:
    item = resolve_3d_choice(choice)
    path = Path(item["asset_url"])
    is_procedural = item["format"].lower() == PROCEDURAL_FORMAT

    pygame.init()
    fullscreen_enabled = fullscreen
    _set_viewer_window(item, fullscreen_enabled)

    display_list: int | None = None

    def rebuild_scene() -> tuple[int | None, list[tuple[int, int, int, int, int]], Path]:
        scene_path = path
        if is_procedural:
            return _build_procedural_display_list(item), _build_overlay(item, fullscreen_enabled), scene_path

        scene_path = local_model_path(item)
        if not model_file_ready_for_opengl(scene_path, item):
            scene_path = download_3d_object(item["id"], overwrite=True)

        if item["format"].lower() not in {"glb", "stl", "obj"}:
            pygame.quit()
            raise ValueError(f"{item['title']} is a {item['format']} asset, not an interactive 3D mesh.")

        color = CATEGORY_COLORS.get(item["category"], (0.55, 0.72, 0.92))
        meshes = _load_meshes(scene_path)
        parts = _normalized_mesh_parts(meshes, item, color)
        boost = 1.0
        if item["format"].lower() == "glb":
            boost = 1.18
        if item["id"] == "james-webb-space-telescope":
            boost = 1.45
        return _build_mesh_parts_display_list(parts, material_boost=boost), _build_overlay(item, fullscreen_enabled), scene_path

    display_list, overlay, path = rebuild_scene()
    clock = pygame.time.Clock()
    rot_x, rot_y, zoom, scene_scale = _viewer_defaults(item)
    auto_spin = True
    dragging = False
    last_mouse = (0, 0)
    rendered_frames = 0

    try:
        while True:
            for event in pygame.event.get():
                if event.type == QUIT:
                    raise SystemExit
                if event.type == KEYDOWN:
                    if event.key in (K_ESCAPE, pygame.K_q):
                        raise SystemExit
                    if event.key == pygame.K_SPACE:
                        auto_spin = not auto_spin
                    if event.key == pygame.K_r:
                        rot_x, rot_y, zoom, scene_scale = _viewer_defaults(item)
                    if event.key == pygame.K_F11:
                        fullscreen_enabled = not fullscreen_enabled
                        _set_viewer_window(item, fullscreen_enabled)
                        display_list, overlay, path = rebuild_scene()
                elif event.type == MOUSEBUTTONDOWN:
                    if event.button == 1:
                        dragging = True
                        last_mouse = event.pos
                    elif event.button == 4:
                        zoom = min(zoom + 0.35, -2.0)
                    elif event.button == 5:
                        zoom = max(zoom - 0.35, -12.0)
                elif event.type == MOUSEBUTTONUP and event.button == 1:
                    dragging = False
                elif event.type == MOUSEMOTION and dragging:
                    dx = event.pos[0] - last_mouse[0]
                    dy = event.pos[1] - last_mouse[1]
                    rot_y += dx * 0.42
                    rot_x += dy * 0.42
                    last_mouse = event.pos

            if auto_spin and not dragging:
                rot_y += AUTO_SPEED

            glClearColor(*BG_COLOR)
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            glLoadIdentity()
            glTranslatef(0.0, 0.0, zoom)
            glRotatef(rot_x, 1.0, 0.0, 0.0)
            glRotatef(rot_y, 0.0, 1.0, 0.0)
            glScalef(scene_scale, scene_scale, scene_scale)
            if display_list is not None:
                glCallList(display_list)

            _draw_overlay(overlay)
            pygame.display.flip()
            rendered_frames += 1
            if screenshot_path is not None and max_frames is not None and rendered_frames >= max_frames:
                _capture_current_frame(screenshot_path)
                raise SystemExit
            clock.tick(60)
    except SystemExit:
        if display_list is not None:
            glDeleteLists(display_list, 1)
        for texture, *_ in overlay:
            glDeleteTextures([texture])
        pygame.quit()
        return Path(path)


def capture_3d_snapshot(choice: str, output_path: Path, frames: int = 18) -> Path:
    open_local_3d_viewer(choice, screenshot_path=output_path, max_frames=max(1, frames))
    return output_path


def main() -> None:
    choice = sys.argv[1] if len(sys.argv) > 1 else "asteroid"
    open_local_3d_viewer(choice)


if __name__ == "__main__":
    main()
