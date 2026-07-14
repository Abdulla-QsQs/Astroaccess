from __future__ import annotations

from html import escape
from pathlib import Path

from astroaccess.lesson import Lesson
from astroaccess.safe_io import write_text


def export_html_packet(
    lesson: Lesson,
    output_dir: Path,
    diagram_paths: list[Path],
    asset_paths: list[Path] | None = None,
    overwrite: bool = False,
) -> Path:
    all_visual_paths = [*(asset_paths or []), *diagram_paths]
    diagram_markup = "\n".join(
        f'<figure><img src="{escape(path.name)}" alt="Accessible diagram for {escape(lesson.title)}"><figcaption>{escape(path.name)}</figcaption></figure>'
        for path in all_visual_paths
    )
    goals = "\n".join(f"<li>{escape(goal)}</li>" for goal in lesson.learning_goals)
    keywords = "\n".join(
        f"<dt>{escape(word)}</dt><dd>{escape(definition)}</dd>"
        for word, definition in lesson.key_words.items()
    )
    blocks = "\n".join(
        f"<section><h2>{escape(block.heading)}</h2><p>{escape(block.body)}</p></section>"
        for block in lesson.content_blocks
    )
    sources = "\n".join(
        f'<li>{escape(source["title"])} — {escape(source["license"])} — <a href="{escape(source["url"])}">{escape(source["attribution"])}</a></li>'
        for source in lesson.source_notes
    )
    accessibility = "\n".join(f"<li>{escape(note)}</li>" for note in lesson.accessibility_notes)
    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{escape(lesson.title)} | AstroAccess</title>
  <style>
    :root {{
      color-scheme: light;
      --ink: #08111f;
      --paper: #ffffff;
      --accent: #0b5fff;
      --soft: #eef5ff;
    }}
    body {{
      margin: 0;
      background: var(--paper);
      color: var(--ink);
      font-family: Arial, Helvetica, sans-serif;
      font-size: 20px;
      line-height: 1.55;
    }}
    main {{
      max-width: 980px;
      margin: 0 auto;
      padding: 48px 56px 80px;
    }}
    header {{
      border-bottom: 8px solid var(--accent);
      margin-bottom: 32px;
      padding-bottom: 20px;
    }}
    h1 {{
      font-size: 48px;
      margin: 0 0 12px;
    }}
    h2 {{
      font-size: 32px;
      margin-top: 34px;
    }}
    p, li, dd {{
      max-width: 74ch;
    }}
    figure {{
      margin: 32px 0;
      padding: 20px;
      background: var(--soft);
      border: 3px solid #c7dbff;
    }}
    img {{
      width: 100%;
      height: auto;
      display: block;
    }}
    dt {{
      font-weight: 700;
      margin-top: 12px;
    }}
    a {{
      color: #0647c8;
    }}
    @media print {{
      main {{
        padding: 24mm 18mm;
      }}
      figure {{
        break-inside: avoid;
      }}
    }}
  </style>
</head>
<body>
<main>
  <header>
    <h1>{escape(lesson.title)}</h1>
    <p>{escape(lesson.summary)}</p>
    <p><strong>Age group:</strong> {escape(lesson.age_group)} · <strong>Reading level:</strong> {escape(lesson.reading_level)}</p>
  </header>
  <section>
    <h2>Learning goals</h2>
    <ul>{goals}</ul>
  </section>
  {diagram_markup}
  {blocks}
  <section>
    <h2>Key words</h2>
    <dl>{keywords}</dl>
  </section>
  <section>
    <h2>Accessibility notes</h2>
    <ul>{accessibility}</ul>
  </section>
  <section>
    <h2>Sources and attribution</h2>
    <ul>{sources}</ul>
  </section>
</main>
</body>
</html>
"""
    return write_text(output_dir / f"{lesson.slug}-packet.html", html, overwrite=overwrite)
