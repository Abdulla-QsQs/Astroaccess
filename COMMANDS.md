# AstroAccess command guide

First-time setup from a clean clone or extracted ZIP:

```cmd
setup
```

The setup command creates the local `.venv`, installs AstroAccess, and runs `astro doctor`. After that, every command below works from the project folder without activating Python manually.

## Main dashboard

```cmd
astro
```

Health and version checks:

```cmd
astro doctor
astro --version
```

Use the numbered left panel to move through the catalog, open 3D views, build lesson packets, and run visual QA.

## Lesson packet commands

```cmd
astro make moon-phases --all
astro make moon-phases --pdf
astro make moon-phases --audio
astro make gravity --all
astro make stars --pdf
```

Available lessons:

```text
our-place-in-space
gravity
moon-phases
orbits
stars
galaxies-and-deep-space
```

## 3D viewer commands

```cmd
astro view solar-system
astro view sun
astro view mercury
astro view venus
astro view earth
astro view moon
astro view mars
astro view jupiter
astro view saturn
astro view uranus
astro view neptune
astro view asteroid-belt
astro view colorful-nebula
astro view spiral-galaxy
astro view milky-way
astro view astronaut
astro view space-shuttle
astro view rocket
astro view telescope
astro view webb
```

Fullscreen:

```cmd
astro view solar-system --fullscreen
astro view telescope --fullscreen
```

Inside the viewer:

```text
Drag mouse       rotate
Mouse wheel      zoom
Space            pause/resume auto-spin
R                reset view
F11              fullscreen toggle
Q or Esc         close
```

## 3D catalog and QA

```cmd
astro catalog
astro 3d list
astro 3d show earth
astro 3d show telescope
astro 3d qa asteroid-belt --frames 6 --output-dir outputs\3d-qa
astro 3d qa
```

Downloaded public model files and generated QA screenshots stay in `outputs/`, which is ignored by git.
