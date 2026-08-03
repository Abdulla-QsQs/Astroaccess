from __future__ import annotations

import importlib.util
import os
import platform
import sys
import time
from pathlib import Path

import click

from . import __version__
from .assets import collect_lesson_assets
from .audio import export_spoken_audio
from .diagrams import generate_diagrams
from .exporters.html_export import export_html_packet
from .exporters.narration import export_narration_script
from .exporters.pdf_export import export_pdf_packet
from .identity import HIDE_CURSOR, SHOW_CURSOR, banner, clear_screen, dashboard_frame, loading, planet_count, safe_write, show_intro
from .lesson import list_lessons, load_lesson, load_syllabus
from .paths import ASSETS_DIR, CATALOG_DIR, LESSONS_DIR, OUTPUTS_DIR, SYLLABUS_PATH
from .three_d import download_3d_object, export_3d_viewer, load_3d_catalog, local_model_path, model_file_ready_for_opengl
from .validate import validate_lesson


CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}
NATIVE_3D_FORMATS = {"glb", "stl", "obj", "procedural"}
LESSON_CHOICE = click.Choice(list(list_lessons()), case_sensitive=False)


def _dashboard_enabled() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty() and not os.environ.get("ASTRO_TEXT_MODE")


def _read_dashboard_key() -> str | None:
    if os.name == "nt":
        try:
            import msvcrt

            if msvcrt.kbhit():
                key = msvcrt.getwch()
                if key in {"\x00", "\xe0"} and msvcrt.kbhit():
                    msvcrt.getwch()
                    return None
                return key.lower()
        except Exception:
            return None
    return None


def _plain_catalog() -> None:
    click.echo(banner(color=True), color=True)
    click.secho("[ lessons ]", fg="cyan", bold=True)
    for slug in list_lessons():
        click.echo(f"  {slug}")
    click.echo("")
    click.secho("[ 3d categories ]", fg="cyan", bold=True)
    categories = sorted({item["category"] for item in load_3d_catalog() if item["format"].lower() in NATIVE_3D_FORMATS})
    for category in categories:
        click.echo(f"  {category}")
    click.echo("")
    click.secho("[ 3d objects ]", fg="cyan", bold=True)
    for item in load_3d_catalog():
        if item["format"].lower() in NATIVE_3D_FORMATS:
            click.echo(f"  {item['id']} ({item['title']})")


def _lesson_slugs() -> list[str]:
    return list(list_lessons())


def _view_choices() -> dict[str, tuple[str, str, bool]]:
    return {
        "1": ("solar-system", "Solar system", False),
        "2": ("earth", "Earth", False),
        "3": ("saturn", "Saturn", False),
        "4": ("asteroid-belt", "Asteroid belt", False),
        "5": ("colorful-nebula", "Nebula", False),
        "6": ("telescope", "Hubble telescope", False),
        "7": ("webb", "James Webb", False),
        "8": ("solar-system", "Fullscreen solar system", True),
    }


def _native_3d_items() -> list[dict]:
    return [item for item in load_3d_catalog() if item["format"].lower() in NATIVE_3D_FORMATS]


def _category_names() -> list[str]:
    return sorted({item["category"] for item in _native_3d_items()})


def _page_index(page: str, prefix: str) -> int:
    if not page.startswith(prefix):
        return 0
    parts = page.split(":")
    try:
        return max(0, int(parts[-1]))
    except (TypeError, ValueError):
        return 0


def _page_slice(items: list, page_index: int, page_size: int = 7) -> tuple[list, bool, bool]:
    start = page_index * page_size
    visible = items[start : start + page_size]
    has_previous = page_index > 0
    has_next = start + page_size < len(items)
    return visible, has_previous, has_next


def _category_from_page(page: str) -> str:
    parts = page.split(":")
    return parts[1] if len(parts) >= 2 else ""


def _dashboard_lines(page: str, message: str = "") -> list[str]:
    heading = click.style("ASTROACCESS", fg="red", bold=True)
    hint = click.style("Type number. Q exits.", fg="bright_black")
    back = click.style("9. Back", fg="yellow")
    lines: list[str] = [heading, hint, ""]
    if page == "main":
        lines += [
            click.style("MAIN MENU", fg="cyan", bold=True),
            "1. Catalog",
            "2. View 3D object",
            "3. Build lesson packet",
            "4. Lessons",
            "5. 3D visual QA",
            "6. Help / controls",
            "7. Fullscreen solar system",
            "8. System check",
            "0. Exit",
        ]
    elif page == "catalog":
        lines += [
            click.style("CATALOG", fg="cyan", bold=True),
            "1. Lessons",
            "2. 3D categories",
            "3. 3D objects",
            back,
            "0. Exit",
        ]
    elif page == "catalog-lessons":
        lines += [click.style("LESSONS", fg="cyan", bold=True)]
        lines += [f"{idx}. {slug[:24]}" for idx, slug in enumerate(_lesson_slugs(), 1)]
        lines += ["", back, "0. Exit"]
    elif page.startswith("catalog-categories"):
        categories = _category_names()
        current_page = _page_index(page, "catalog-categories")
        visible, has_previous, has_next = _page_slice(categories, current_page)
        lines += [click.style("3D CATEGORIES", fg="cyan", bold=True)]
        lines += [click.style("Pick one to show objects.", fg="bright_black")]
        lines += [f"{idx}. {category[:27]}" for idx, category in enumerate(visible, 1)]
        if has_next:
            lines.append(click.style("8. More categories", fg="yellow"))
        elif has_previous:
            lines.append(click.style("8. Previous categories", fg="yellow"))
        lines += ["", back, "0. Exit"]
    elif page.startswith("catalog-objects"):
        current_page = _page_index(page, "catalog-objects")
        visible, has_previous, has_next = _page_slice(_native_3d_items(), current_page)
        lines += [click.style("3D OBJECTS", fg="cyan", bold=True)]
        lines += [click.style("Pick one to open.", fg="bright_black")]
        for idx, item in enumerate(visible, 1):
            lines.append(f"{idx}. {item['id'][:27]}")
        if has_next:
            lines.append(click.style("8. More objects", fg="yellow"))
        elif has_previous:
            lines.append(click.style("8. Previous objects", fg="yellow"))
        lines += ["", back, "0. Exit"]
    elif page.startswith("category-objects:"):
        category = _category_from_page(page)
        category_items = [item for item in _native_3d_items() if item["category"] == category]
        current_page = _page_index(page, "category-objects")
        visible, has_previous, has_next = _page_slice(category_items, current_page)
        lines += [click.style(category.upper()[:30], fg="cyan", bold=True)]
        lines += [click.style("Pick one to open.", fg="bright_black")]
        for idx, item in enumerate(visible, 1):
            lines.append(f"{idx}. {item['id'][:27]}")
        if has_next:
            lines.append(click.style("8. More in category", fg="yellow"))
        elif has_previous:
            lines.append(click.style("8. Previous in category", fg="yellow"))
        lines += ["", back, "0. Exit"]
    elif page == "view":
        lines += [click.style("OPEN 3D", fg="cyan", bold=True)]
        for key, (_choice, label, fullscreen) in _view_choices().items():
            suffix = " [fullscreen]" if fullscreen else ""
            lines.append(f"{key}. {label}{suffix}")
        lines += ["", back, "0. Exit"]
    elif page == "make":
        slugs = _lesson_slugs()
        lines += [click.style("BUILD PACKET", fg="cyan", bold=True)]
        lines += [f"{idx}. {slug[:25]}" for idx, slug in enumerate(slugs, 1)]
        lines += ["", "Builds full packet.", back, "0. Exit"]
    elif page == "lessons":
        lines += [click.style("LESSONS", fg="cyan", bold=True)]
        for idx, slug in enumerate(_lesson_slugs(), 1):
            item = load_lesson(slug)
            lines.append(f"{idx}. {item.title[:25]}")
        lines += ["", back, "0. Exit"]
    elif page == "qa":
        lines += [
            click.style("3D VISUAL QA", fg="cyan", bold=True),
            "1. Capture all 3D views",
            "2. Capture asteroid belt",
            "",
            "Windows will open briefly.",
            back,
            "0. Exit",
        ]
    elif page == "help":
        lines += [
            click.style("HELP / CONTROLS", fg="cyan", bold=True),
            "Menu:",
            "  type a number",
            "  9 goes back",
            "  0 or q exits",
            "",
            "3D viewer:",
            "  drag rotates",
            "  wheel zooms",
            "  F11 fullscreen",
            "  Q closes",
            "",
            "Animation loops here.",
            back,
            "0. Exit",
        ]
    elif page == "doctor":
        data_ready = all(path.exists() for path in (SYLLABUS_PATH, LESSONS_DIR, ASSETS_DIR, CATALOG_DIR / "three_d.yaml"))
        lines += [
            click.style("SYSTEM CHECK", fg="cyan", bold=True),
            f"Version: {__version__}",
            f"Python: {platform.python_version()}",
            f"Lesson data: {'OK' if data_ready else 'MISSING'}",
            f"Outputs: {str(OUTPUTS_DIR)[-22:]}",
            "",
            "Full check:",
            "  astro doctor",
            "",
            back,
            "0. Exit",
        ]
    if message:
        lines += ["", click.style("STATUS", fg="cyan", bold=True), message[:31]]
    return lines[:35]


def _dashboard_message(text: str, *, seconds: float = 1.0) -> None:
    clear_screen()
    safe_write(dashboard_frame(left_lines=_dashboard_lines("main", text), panel_title="ASTROACCESS", planet_index=0, animated=True))
    safe_write("\n")
    sys.stdout.flush()
    time.sleep(seconds)


def _run_build(slug: str) -> str:
    item = load_lesson(slug)
    issues = validate_lesson(item)
    if issues:
        return f"{slug}: validation issue"
    asset_paths = collect_lesson_assets(item, output_dir=OUTPUTS_DIR, overwrite=True, copy_to_output=False)
    diagram_paths = generate_diagrams(item, output_dir=OUTPUTS_DIR, overwrite=True) if not asset_paths else []
    export_pdf_packet(item, output_dir=OUTPUTS_DIR, visual_paths=[*asset_paths, *diagram_paths], overwrite=True)
    export_narration_script(item, output_dir=OUTPUTS_DIR, overwrite=True)
    export_spoken_audio(item, output_dir=OUTPUTS_DIR, overwrite=True)
    return f"Built {slug}"


def run_dashboard(initial_page: str = "main") -> None:
    """Interactive CLI shell: left panel menus, right panel looping planets."""
    if not _dashboard_enabled():
        _plain_catalog() if initial_page.startswith("catalog") else click.echo(banner(color=True), color=True)
        return
    page = initial_page
    previous_pages: list[str] = ["main"]
    planet_index = 0
    message = ""
    safe_write(HIDE_CURSOR)
    try:
        while True:
            clear_screen()
            safe_write(dashboard_frame(left_lines=_dashboard_lines(page, message), panel_title="ASTROACCESS", planet_index=planet_index, animated=True))
            safe_write("\n")
            sys.stdout.flush()
            key: str | None = None
            for _ in range(10):
                key = _read_dashboard_key()
                if key:
                    break
                time.sleep(0.10)
            planet_index = (planet_index + 1) % planet_count()
            message = ""
            if not key:
                continue
            if key in {"q", "\x1b", "0"}:
                break
            if key == "9":
                page = previous_pages.pop() if previous_pages else "main"
                continue

            if page == "main":
                if key == "1":
                    previous_pages.append("main")
                    page = "catalog"
                elif key == "2":
                    previous_pages.append("main")
                    page = "view"
                elif key == "3":
                    previous_pages.append("main")
                    page = "make"
                elif key == "4":
                    previous_pages.append("main")
                    page = "lessons"
                elif key == "5":
                    previous_pages.append("main")
                    page = "qa"
                elif key == "6":
                    previous_pages.append("main")
                    page = "help"
                elif key == "7":
                    _dashboard_message("Opening fullscreen...")
                    from .viewer3d import open_local_3d_viewer

                    open_local_3d_viewer("solar-system", fullscreen=True)
                elif key == "8":
                    previous_pages.append("main")
                    page = "doctor"
            elif page == "catalog":
                mapping = {"1": "catalog-lessons", "2": "catalog-categories", "3": "catalog-objects"}
                if key in mapping:
                    previous_pages.append("catalog")
                    page = mapping[key]
            elif page.startswith("catalog-categories"):
                categories = _category_names()
                current_page = _page_index(page, "catalog-categories")
                visible, has_previous, has_next = _page_slice(categories, current_page)
                if key.isdigit() and 1 <= int(key) <= len(visible):
                    category = visible[int(key) - 1]
                    previous_pages.append(page)
                    page = f"category-objects:{category}:0"
                elif key == "8" and has_next:
                    page = f"catalog-categories:{current_page + 1}"
                elif key == "8" and has_previous:
                    page = f"catalog-categories:{current_page - 1}"
            elif page.startswith("catalog-objects"):
                current_page = _page_index(page, "catalog-objects")
                visible, has_previous, has_next = _page_slice(_native_3d_items(), current_page)
                if key.isdigit() and 1 <= int(key) <= len(visible):
                    item = visible[int(key) - 1]
                    _dashboard_message(f"Opening {item['title'][:20]}...")
                    from .viewer3d import open_local_3d_viewer

                    open_local_3d_viewer(item["id"])
                elif key == "8" and has_next:
                    page = f"catalog-objects:{current_page + 1}"
                elif key == "8" and has_previous:
                    page = f"catalog-objects:{current_page - 1}"
            elif page.startswith("category-objects:"):
                category = _category_from_page(page)
                category_items = [item for item in _native_3d_items() if item["category"] == category]
                current_page = _page_index(page, "category-objects")
                visible, has_previous, has_next = _page_slice(category_items, current_page)
                if key.isdigit() and 1 <= int(key) <= len(visible):
                    item = visible[int(key) - 1]
                    _dashboard_message(f"Opening {item['title'][:20]}...")
                    from .viewer3d import open_local_3d_viewer

                    open_local_3d_viewer(item["id"])
                elif key == "8" and has_next:
                    page = f"category-objects:{category}:{current_page + 1}"
                elif key == "8" and has_previous:
                    page = f"category-objects:{category}:{current_page - 1}"
            elif page == "view":
                choices = _view_choices()
                if key in choices:
                    choice, label, fullscreen = choices[key]
                    _dashboard_message(f"Opening {label}...")
                    from .viewer3d import open_local_3d_viewer

                    open_local_3d_viewer(choice, fullscreen=fullscreen)
            elif page == "make":
                slugs = _lesson_slugs()
                if key.isdigit() and 1 <= int(key) <= len(slugs):
                    slug = slugs[int(key) - 1]
                    _dashboard_message(f"Building {slug}...", seconds=0.5)
                    message = _run_build(slug)
            elif page == "lessons":
                slugs = _lesson_slugs()
                if key.isdigit() and 1 <= int(key) <= len(slugs):
                    lesson_item = load_lesson(slugs[int(key) - 1])
                    message = lesson_item.title[:31]
            elif page == "qa":
                if key in {"1", "2"}:
                    target = "asteroid-belt" if key == "2" else None
                    _dashboard_message("Capturing QA...")
                    from .viewer3d import capture_3d_snapshot

                    qa_dir = OUTPUTS_DIR / "3d-qa"
                    qa_dir.mkdir(parents=True, exist_ok=True)
                    if target:
                        capture_3d_snapshot(target, qa_dir / f"{target}.png", frames=6)
                        message = "Captured asteroid-belt"
                    else:
                        for item in load_3d_catalog():
                            if item["format"].lower() in NATIVE_3D_FORMATS:
                                capture_3d_snapshot(item["id"], qa_dir / f"{item['id']}.png", frames=4)
                        message = "Captured all 3D QA"
    finally:
        safe_write(SHOW_CURSOR)
        clear_screen()


@click.group(context_settings=CONTEXT_SETTINGS, invoke_without_command=True)
@click.version_option(version=__version__, prog_name="AstroAccess")
@click.pass_context
def main(ctx: click.Context) -> None:
    """Generate accessible astronomy lesson packets."""
    if ctx.invoked_subcommand is None:
        run_dashboard("main")


@main.command("doctor")
def doctor() -> None:
    """Check Python, dependencies, packaged data, and output permissions."""
    checks: list[tuple[str, bool, str]] = []
    checks.append(("Python 3.11+", sys.version_info >= (3, 11), platform.python_version()))

    for module_name in ("click", "yaml", "PIL", "reportlab", "numpy", "pygame", "OpenGL", "trimesh"):
        available = importlib.util.find_spec(module_name) is not None
        checks.append((f"module {module_name}", available, "available" if available else "missing"))

    data_paths = (
        ("syllabus", SYLLABUS_PATH),
        ("lessons", LESSONS_DIR),
        ("assets", ASSETS_DIR),
        ("3D catalog", CATALOG_DIR / "three_d.yaml"),
    )
    for label, path in data_paths:
        checks.append((label, path.exists(), str(path)))

    output_ready = False
    output_detail = str(OUTPUTS_DIR)
    try:
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        probe = OUTPUTS_DIR / ".astroaccess-write-test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        output_ready = True
    except OSError as exc:
        output_detail = f"{OUTPUTS_DIR} ({exc})"
    checks.append(("writable outputs", output_ready, output_detail))

    click.secho(f"AstroAccess {__version__} health check", fg="cyan", bold=True)
    failed = False
    for label, passed, detail in checks:
        failed = failed or not passed
        marker = "OK" if passed else "FAIL"
        color = "green" if passed else "red"
        click.secho(f"[{marker}] {label}: {detail}", fg=color)
    if failed:
        raise click.ClickException("AstroAccess is not ready. Run setup.bat again.")
    click.secho("Ready. Run `astro` or `astro catalog`.", fg="green", bold=True)


@main.command("banner")
def show_banner() -> None:
    """Show the AstroAccess CLI identity header."""
    if _dashboard_enabled():
        run_dashboard("main")
    else:
        click.echo(banner(color=True), color=True)


@main.command("intro")
def show_animated_intro() -> None:
    """Play the animated planet ASCII intro."""
    show_intro(loop=_dashboard_enabled())


@main.command("catalog")
def simple_catalog() -> None:
    """Show the simple command catalog: lessons and 3D categories."""
    if _dashboard_enabled():
        run_dashboard("catalog")
    else:
        _plain_catalog()


@main.command("make")
@click.argument("lesson_slug", type=LESSON_CHOICE)
@click.option("--all", "make_all", is_flag=True, help="Generate packet, PDF, script, and audio.")
@click.option("--pdf", is_flag=True, help="Generate PDF packet.")
@click.option("--html", "html_flag", is_flag=True, help="Generate HTML packet.")
@click.option("--audio", is_flag=True, help="Generate narration WAV.")
@click.option("--script", "script_flag", is_flag=True, help="Generate narration text.")
@click.option("--3d", "three_d_choice", default=None, help="Generate source-backed 3D output by category or object id.")
@click.option("--view", is_flag=True, help="Open a local pygame 3D window after downloading/generating 3D output.")
@click.option("--overwrite", is_flag=True, default=True, help="Overwrite stable output files. Enabled by default for simple commands.")
def simple_make(
    lesson_slug: str,
    make_all: bool,
    pdf: bool,
    html_flag: bool,
    audio: bool,
    script_flag: bool,
    three_d_choice: str | None,
    view: bool,
    overwrite: bool,
) -> None:
    """Simple builder: choose a lesson and optional flags."""
    item = load_lesson(lesson_slug)
    issues = validate_lesson(item)
    if issues:
        for issue in issues:
            click.echo(f"- {issue}")
        raise click.Abort()

    if not any([make_all, pdf, html_flag, audio, script_flag, three_d_choice]):
        make_all = True

    asset_paths = collect_lesson_assets(
        item,
        output_dir=OUTPUTS_DIR,
        overwrite=overwrite,
        copy_to_output=html_flag,
    )
    diagram_paths = generate_diagrams(item, output_dir=OUTPUTS_DIR, overwrite=overwrite) if not asset_paths or html_flag else []
    made: list[Path] = []

    if html_flag:
        made.append(export_html_packet(item, output_dir=OUTPUTS_DIR, diagram_paths=diagram_paths, asset_paths=asset_paths, overwrite=overwrite))
    if make_all or pdf:
        made.append(export_pdf_packet(item, output_dir=OUTPUTS_DIR, visual_paths=[*asset_paths, *diagram_paths], overwrite=overwrite))
    if make_all or script_flag:
        made.append(export_narration_script(item, output_dir=OUTPUTS_DIR, overwrite=overwrite))
    if make_all or audio:
        made.append(export_spoken_audio(item, output_dir=OUTPUTS_DIR, overwrite=overwrite))
    if three_d_choice:
        try:
            from .three_d import resolve_3d_choice

            three_d_item = resolve_3d_choice(three_d_choice)
            viewer_path = export_3d_viewer(three_d_choice, output_dir=OUTPUTS_DIR, overwrite=overwrite)
            if three_d_item["format"].lower() == "procedural":
                made.append(viewer_path)
            else:
                model_path = download_3d_object(three_d_choice, overwrite=False)
                made.extend([model_path, viewer_path])
        except (FileNotFoundError, OSError, ValueError) as exc:
            raise click.ClickException(str(exc)) from exc
        if view:
            from .viewer3d import open_local_3d_viewer

            open_local_3d_viewer(three_d_choice)

    click.echo("Generated:")
    for path in made:
        click.echo(f"- {path}")


@main.command("view")
@click.argument("three_d_choice")
@click.option("--fullscreen", is_flag=True, help="Open the local OpenGL viewer fullscreen. F11 toggles while running.")
def simple_view(three_d_choice: str, fullscreen: bool) -> None:
    """Open a source-backed 3D object in a local pygame window."""
    from .viewer3d import open_local_3d_viewer

    try:
        loading(f"opening 3D viewer for {three_d_choice}")
        path = open_local_3d_viewer(three_d_choice, fullscreen=fullscreen)
        click.echo(f"Viewed: {path}")
    except (FileNotFoundError, OSError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc


@main.group(context_settings=CONTEXT_SETTINGS)
def syllabus() -> None:
    """Inspect the curated AstroAccess syllabus."""


@syllabus.command("show")
def syllabus_show() -> None:
    data = load_syllabus()
    click.echo(data["title"])
    click.echo("=" * len(data["title"]))
    for lesson in data["lessons"]:
        click.echo(f"- {lesson['slug']}: {lesson['title']} ({lesson['status']})")


@main.group(context_settings=CONTEXT_SETTINGS)
def lesson() -> None:
    """Inspect curated lessons."""


@lesson.command("list")
def lesson_list() -> None:
    click.echo(banner())
    click.echo("[ catalog ] curated lessons")
    for slug in list_lessons():
        item = load_lesson(slug)
        issues = validate_lesson(item)
        status = "ok" if not issues else f"{len(issues)} issue(s)"
        click.echo(f"{slug} - {item.title} - {status}")


@lesson.command("show")
@click.argument("slug", type=LESSON_CHOICE)
def lesson_show(slug: str) -> None:
    item = load_lesson(slug)
    click.echo(item.title)
    click.echo("=" * len(item.title))
    click.echo(item.summary)
    click.echo("")
    click.echo("Learning goals:")
    for goal in item.learning_goals:
        click.echo(f"- {goal}")
    issues = validate_lesson(item)
    if issues:
        click.echo("")
        click.echo("Validation issues:")
        for issue in issues:
            click.echo(f"- {issue}")


@main.group(context_settings=CONTEXT_SETTINGS)
def validate() -> None:
    """Validate lessons before export."""


@validate.command("lesson")
@click.argument("slug", type=LESSON_CHOICE)
def validate_one(slug: str) -> None:
    item = load_lesson(slug)
    issues = validate_lesson(item)
    if not issues:
        click.echo(f"{slug}: valid")
        return
    click.echo(f"{slug}: {len(issues)} issue(s)")
    for issue in issues:
        click.echo(f"- {issue}")
    raise click.Abort()


@main.group(context_settings=CONTEXT_SETTINGS)
def generate() -> None:
    """Generate diagrams and lesson outputs."""


@generate.command("diagrams")
@click.argument("slug", type=LESSON_CHOICE)
@click.option("--output-dir", type=click.Path(path_type=Path), default=OUTPUTS_DIR)
@click.option("--overwrite", is_flag=True, help="Overwrite existing generated files.")
def generate_diagrams_command(slug: str, output_dir: Path, overwrite: bool) -> None:
    item = load_lesson(slug)
    paths = generate_diagrams(item, output_dir=output_dir, overwrite=overwrite)
    for path in paths:
        click.echo(path)


@generate.command("html")
@click.argument("slug", type=LESSON_CHOICE)
@click.option("--output-dir", type=click.Path(path_type=Path), default=OUTPUTS_DIR)
@click.option("--overwrite", is_flag=True, help="Overwrite existing generated files.")
def generate_html_command(slug: str, output_dir: Path, overwrite: bool) -> None:
    item = load_lesson(slug)
    issues = validate_lesson(item)
    if issues:
        for issue in issues:
            click.echo(f"- {issue}")
        raise click.Abort()
    asset_paths = collect_lesson_assets(item, output_dir=output_dir, overwrite=overwrite, copy_to_output=True)
    diagram_paths = generate_diagrams(item, output_dir=output_dir, overwrite=overwrite)
    path = export_html_packet(item, output_dir=output_dir, diagram_paths=diagram_paths, asset_paths=asset_paths, overwrite=overwrite)
    click.echo(path)


@generate.command("script")
@click.argument("slug", type=LESSON_CHOICE)
@click.option("--output-dir", type=click.Path(path_type=Path), default=OUTPUTS_DIR)
@click.option("--overwrite", is_flag=True, help="Overwrite existing generated files.")
def generate_script_command(slug: str, output_dir: Path, overwrite: bool) -> None:
    item = load_lesson(slug)
    path = export_narration_script(item, output_dir=output_dir, overwrite=overwrite)
    click.echo(path)


@generate.command("audio")
@click.argument("slug", type=LESSON_CHOICE)
@click.option("--output-dir", type=click.Path(path_type=Path), default=OUTPUTS_DIR)
@click.option("--overwrite", is_flag=True, help="Overwrite existing generated files.")
def generate_audio_command(slug: str, output_dir: Path, overwrite: bool) -> None:
    item = load_lesson(slug)
    path = export_spoken_audio(item, output_dir=output_dir, overwrite=overwrite)
    click.echo(path)


@generate.command("pdf")
@click.argument("slug", type=LESSON_CHOICE)
@click.option("--output-dir", type=click.Path(path_type=Path), default=OUTPUTS_DIR)
@click.option("--overwrite", is_flag=True, help="Overwrite existing generated files.")
def generate_pdf_command(slug: str, output_dir: Path, overwrite: bool) -> None:
    item = load_lesson(slug)
    issues = validate_lesson(item)
    if issues:
        for issue in issues:
            click.echo(f"- {issue}")
        raise click.Abort()
    asset_paths = collect_lesson_assets(item, output_dir=output_dir, overwrite=overwrite, copy_to_output=False)
    diagram_paths = generate_diagrams(item, output_dir=output_dir, overwrite=overwrite) if not asset_paths else []
    path = export_pdf_packet(item, output_dir=output_dir, visual_paths=[*asset_paths, *diagram_paths], overwrite=overwrite)
    click.echo(path)


@generate.command("3d-viewer")
@click.argument("object_id")
@click.option("--output-dir", type=click.Path(path_type=Path), default=OUTPUTS_DIR)
@click.option("--download/--no-download", default=False, help="Download public source asset first when possible.")
@click.option("--overwrite", is_flag=True, help="Overwrite existing generated files.")
def generate_3d_viewer_command(object_id: str, output_dir: Path, download: bool, overwrite: bool) -> None:
    if download:
        try:
            path = download_3d_object(object_id, overwrite=overwrite)
            click.echo(f"Downloaded: {path}")
        except ValueError as exc:
            click.echo(f"[i] {exc}")
    path = export_3d_viewer(object_id, output_dir=output_dir, overwrite=overwrite)
    click.echo(path)


@generate.command("all")
@click.argument("slug", type=LESSON_CHOICE)
@click.option("--output-dir", type=click.Path(path_type=Path), default=OUTPUTS_DIR)
@click.option("--with-3d", "three_d_object_id", default=None, help="Also generate a 3D viewer for a source-backed catalog object.")
@click.option("--download-3d", is_flag=True, help="Download the 3D object before generating its viewer.")
@click.option("--overwrite", is_flag=True, help="Overwrite existing generated files.")
def generate_all_command(
    slug: str,
    output_dir: Path,
    three_d_object_id: str | None,
    download_3d: bool,
    overwrite: bool,
) -> None:
    item = load_lesson(slug)
    issues = validate_lesson(item)
    if issues:
        for issue in issues:
            click.echo(f"- {issue}")
        raise click.Abort()
    asset_paths = collect_lesson_assets(item, output_dir=output_dir, overwrite=overwrite, copy_to_output=False)
    diagram_paths = generate_diagrams(item, output_dir=output_dir, overwrite=overwrite) if not asset_paths else []
    pdf_path = export_pdf_packet(item, output_dir=output_dir, visual_paths=[*asset_paths, *diagram_paths], overwrite=overwrite)
    script_path = export_narration_script(item, output_dir=output_dir, overwrite=overwrite)
    audio_path = export_spoken_audio(item, output_dir=output_dir, overwrite=overwrite)
    three_d_paths: list[Path] = []
    if three_d_object_id:
        if download_3d:
            try:
                three_d_paths.append(download_3d_object(three_d_object_id, overwrite=overwrite))
            except ValueError as exc:
                click.echo(f"[i] {exc}")
        three_d_paths.append(export_3d_viewer(three_d_object_id, output_dir=output_dir, overwrite=overwrite))
    click.echo("Generated:")
    for path in [*asset_paths, *diagram_paths, pdf_path, script_path, audio_path, *three_d_paths]:
        click.echo(f"- {path}")


@main.group("3d", context_settings=CONTEXT_SETTINGS)
def three_d() -> None:
    """Inspect and download source-backed public 3D objects."""


@three_d.command("list")
def three_d_list() -> None:
    click.echo(banner(color=True), color=True)
    click.secho("[ 3d catalog ] source-backed objects", fg="cyan", bold=True)
    for item in load_3d_catalog():
        viewable = "native-viewer" if item["format"].lower() in NATIVE_3D_FORMATS else "asset-only"
        color = "green" if viewable == "native-viewer" else "yellow"
        click.secho(f"{item['id']} - {item['title']} - {item['category']} - {item['format']} - {viewable}", fg=color)


@three_d.command("show")
@click.argument("object_id")
def three_d_show(object_id: str) -> None:
    from .three_d import resolve_3d_choice

    try:
        item = resolve_3d_choice(object_id)
    except FileNotFoundError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(f"{item['title']}")
    click.echo("=" * len(item["title"]))
    click.echo(f"ID: {item['id']}")
    click.echo(f"Category: {item['category']}")
    click.echo(f"Format: {item['format']}")
    click.echo(f"Attribution: {item['attribution']}")
    click.echo(f"Page: {item['page_url']}")
    click.echo(f"Asset: {item['asset_url']}")
    if item.get("notes"):
        click.echo(f"Notes: {item['notes']}")
    if item.get("geometry"):
        click.echo("")
        click.echo("Geometry:")
        for part in item["geometry"]:
            if isinstance(part, dict):
                for name, description in part.items():
                    click.echo(f"- {name}: {description}")
            else:
                click.echo(f"- {part}")
    if item.get("verification"):
        click.echo("")
        click.echo(f"Verification: {item['verification']}")


@three_d.command("verify")
@click.argument("object_id")
def three_d_verify(object_id: str) -> None:
    """Show whether a 3D catalog item is built from real local geometry."""
    from .three_d import resolve_3d_choice

    try:
        item = resolve_3d_choice(object_id)
    except FileNotFoundError as exc:
        raise click.ClickException(str(exc)) from exc
    click.echo(banner(color=True), color=True)
    click.echo(f"[ verify 3D ] {item['title']}")
    click.echo(f"ID: {item['id']}")
    click.echo(f"Format: {item['format']}")
    click.echo(f"Procedure: {item.get('procedure', 'external mesh')}")
    click.echo("")
    geometry = item.get("geometry") or []
    if geometry:
        click.echo("[ geometry pieces ]")
        for part in geometry:
            if isinstance(part, dict):
                for name, description in part.items():
                    click.echo(f"  - {name}: {description}")
            else:
                click.echo(f"  - {part}")
    elif item["format"].lower() in {"glb", "stl", "obj"}:
        click.echo("[ geometry pieces ]")
        click.echo("  - external source-backed mesh file")
    else:
        click.echo("[ geometry pieces ]")
        click.echo("  - no geometry verification notes recorded yet")
    click.echo("")
    click.echo(f"[ verification ] {item.get('verification', 'Source-backed catalog item; inspect with astro 3d show.')}")
    click.echo("")
    click.echo(f"[ open ] astro view {item['id']}")


@three_d.command("download")
@click.argument("object_id")
@click.option("--overwrite", is_flag=True, help="Overwrite existing downloaded asset.")
def three_d_download(object_id: str, overwrite: bool) -> None:
    try:
        path = download_3d_object(object_id, overwrite=overwrite)
        click.echo(path)
    except (FileNotFoundError, OSError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc


@three_d.command("qa")
@click.argument("objects", nargs=-1)
@click.option("--output-dir", type=click.Path(path_type=Path), default=OUTPUTS_DIR / "3d-qa")
@click.option("--frames", default=18, show_default=True, help="Frames to render before each screenshot.")
@click.option("--download", is_flag=True, help="Download missing GLB/STL/OBJ models before QA.")
def three_d_qa(objects: tuple[str, ...], output_dir: Path, frames: int, download: bool) -> None:
    """Capture screenshots for native 3D objects and build a visual contact sheet."""
    from PIL import Image, ImageDraw, ImageFont

    from .three_d import resolve_3d_choice
    from .viewer3d import capture_3d_snapshot

    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        selected = [resolve_3d_choice(choice) for choice in objects] if objects else [
            item for item in load_3d_catalog() if item["format"].lower() in NATIVE_3D_FORMATS
        ]
    except FileNotFoundError as exc:
        raise click.ClickException(str(exc)) from exc
    screenshots: list[tuple[str, Path]] = []
    skipped: list[str] = []
    for item in selected:
        fmt = item["format"].lower()
        if fmt not in NATIVE_3D_FORMATS:
            skipped.append(f"{item['id']} (not native-viewer)")
            continue
        if fmt != "procedural":
            model_path = local_model_path(item)
            if not model_file_ready_for_opengl(model_path, item):
                if not download:
                    skipped.append(f"{item['id']} (missing local model; add --download)")
                    continue
                download_3d_object(item["id"], overwrite=False)
        screenshot = output_dir / f"{item['id']}.png"
        loading(f"capturing {item['id']}", cycles=12)
        try:
            capture_3d_snapshot(item["id"], screenshot, frames=frames)
            screenshots.append((item["title"], screenshot))
            click.secho(f"[ok] {item['id']} -> {screenshot}", fg="green")
        except Exception as exc:  # QA command should continue so one bad model is visible.
            skipped.append(f"{item['id']} ({exc})")
            click.secho(f"[!] {item['id']}: {exc}", fg="red")

    if screenshots:
        thumbs: list[Image.Image] = []
        font = ImageFont.load_default()
        cell_w, cell_h = 360, 300
        for title, path in screenshots:
            img = Image.open(path).convert("RGB")
            img.thumbnail((cell_w, cell_h - 34), Image.Resampling.LANCZOS)
            cell = Image.new("RGB", (cell_w, cell_h), (8, 10, 18))
            cell.paste(img, ((cell_w - img.width) // 2, 8))
            draw = ImageDraw.Draw(cell)
            draw.text((12, cell_h - 24), title[:44], fill=(232, 240, 255), font=font)
            thumbs.append(cell)
        cols = min(3, len(thumbs))
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), (3, 5, 12))
        for index, thumb in enumerate(thumbs):
            x = (index % cols) * cell_w
            y = (index // cols) * cell_h
            sheet.paste(thumb, (x, y))
        sheet_path = output_dir / "contact-sheet.jpg"
        sheet.save(sheet_path, quality=92)
        click.secho(f"Contact sheet: {sheet_path}", fg="cyan", bold=True)
    if skipped:
        click.secho("Skipped / needs attention:", fg="yellow")
        for item in skipped:
            click.echo(f"- {item}")


if __name__ == "__main__":
    main()
