# AstroAccess

[![Clean install checks](https://github.com/Abdulla-QsQs/Astroaccess/actions/workflows/ci.yml/badge.svg)](https://github.com/Abdulla-QsQs/Astroaccess/actions/workflows/ci.yml)
[![Interactive preview](https://img.shields.io/badge/interactive_preview-Sun_%2B_8_planets-777777)](https://abdulla-qsqs.github.io/Astroaccess/)

AstroAccess is an offline-first astronomy learning toolkit for building accessible lesson packets and opening local 3D space scenes.

The project is designed for classroom and outreach use. It combines curated lesson files, approved public space imagery, narration exports, clean PDF packets, and a native OpenGL viewer for planets, spacecraft, nebulae, galaxies, and other astronomy objects.

## Highlights

- Interactive dashboard-style command-line interface
- Accessible astronomy lesson packets
- PDF exports with structured reading flow
- Narration scripts and spoken audio output
- Local 3D viewer powered by pygame and PyOpenGL
- Texture-mapped planet scenes and curated NASA/public assets
- Visual QA command for checking the 3D catalog
- Offline-first lesson data stored in YAML
- Browser-based Sun and eight-planet 3D preview using the packaged textures

## Live 3D preview

[Open the interactive Sun and planet preview](https://abdulla-qsqs.github.io/Astroaccess/). Choose the Sun or any of the eight planets, drag to rotate, and use the wheel to zoom. The preview uses the same packaged texture set as AstroAccess; the installed application continues to use its native OpenGL viewer.

## Snapshots

| Dashboard | Solar system |
| --- | --- |
| ![AstroAccess dashboard](docs/snapshots/dashboard.png) | ![Solar system viewer](docs/snapshots/solar-system.png) |

| Earth | Nebula |
| --- | --- |
| ![Earth viewer](docs/snapshots/earth.png) | ![Nebula viewer](docs/snapshots/nebula.png) |

| Asteroid belt | James Webb Space Telescope |
| --- | --- |
| ![Asteroid belt viewer](docs/snapshots/asteroid-belt.png) | ![James Webb Space Telescope viewer](docs/snapshots/james-webb.png) |

## Quick start on Windows

Clone and enter the repository:

```cmd
git clone https://github.com/Abdulla-QsQs/Astroaccess.git
cd Astroaccess
```

Set up and open AstroAccess:

```cmd
setup
astro
```

`setup` finds Python 3.11 or newer, creates an isolated `.venv`, installs AstroAccess and its runtime libraries, and runs a health check. If Python is missing and Windows Package Manager is available, setup installs the official Python 3.11 package first.

No Git? Download the repository ZIP, extract it, open Command Prompt inside the extracted folder, and run the same `setup` then `astro` commands.

On macOS or Linux:

```sh
sh setup.sh
sh astro.sh
```

Confirm an installation at any time:

```cmd
astro doctor
astro --version
```

From the dashboard, use the numbered menu:

```text
1. Catalog
2. View 3D object
3. Build lesson packet
4. Lessons
5. 3D visual QA
6. Help / controls
7. Fullscreen solar system
0. Exit
```

The dashboard keeps the controls in the left panel and loops planet ASCII art on the right.

## Direct commands

The dashboard is the easiest path, but direct commands are still available.

```cmd
astro catalog
astro make moon-phases --all
astro make stars --pdf
astro make orbits --audio
astro view solar-system
astro view earth
astro view asteroid-belt
astro view telescope
astro view webb
astro view solar-system --fullscreen
astro 3d qa
```

Generated lesson packets, audio files, screenshots, and downloaded models are written to `outputs/`.

## 3D viewer controls

The native viewer uses the same controls for every 3D object:

- Drag: rotate
- Mouse wheel: zoom
- Space: pause or resume auto-spin
- R: reset view
- F11: toggle fullscreen
- Q or Esc: close

Useful aliases:

```cmd
astro view telescope
astro view hubble
astro view webb
astro view jwst
```

## Lesson catalog

The current syllabus includes:

- Our Place in Space
- Gravity
- Moon Phases
- Orbits
- Stars
- Galaxies and Deep Space

Each lesson is stored as structured YAML so the export pipeline stays repeatable and easy to review.

## Asset policy

AstroAccess uses curated public astronomy assets and local generated diagrams. Source metadata is stored in the project manifest so images and textures can be reviewed before use.

Generated files and downloaded model caches are not committed to the repository. Rebuild them locally with the CLI when needed.

## Project layout

```text
astroaccess/
  cli.py                    command-line dashboard and commands
  viewer3d.py               native OpenGL viewer
  exporters/                PDF, HTML, narration, and presentation exporters
  data/
    lessons/                lesson YAML files
    catalog/three_d.yaml    3D object catalog
    assets/                 approved images, textures, and manifests
outputs/                    generated local files, ignored by git
docs/                       interactive GitHub Pages preview
tests/                      clone and packaging smoke tests
```

## Development checks

```cmd
astro doctor
python -m unittest discover -s tests -v
python -m compileall -q astroaccess
astro 3d qa asteroid-belt --frames 6 --output-dir outputs\3d-qa
```

The repository is intentionally source-focused. Large generated PDFs, audio files, visual QA captures, downloaded public 3D models, and the local virtual environment stay in ignored folders. AstroAccess does not require an API key or secrets file.
