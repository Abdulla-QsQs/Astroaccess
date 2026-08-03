#!/usr/bin/env sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
VENV_DIR="$PROJECT_ROOT/.venv"
PYTHON_BIN=${PYTHON_BIN:-python3}

if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "Python 3.11 or newer is required: https://www.python.org/downloads/" >&2
  exit 1
fi

"$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' || {
  echo "AstroAccess requires Python 3.11 or newer." >&2
  exit 1
}

if [ ! -x "$VENV_DIR/bin/python" ]; then
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m ensurepip --upgrade
"$VENV_DIR/bin/python" -m pip install --upgrade pip setuptools wheel
"$VENV_DIR/bin/python" -m pip install --no-cache-dir --no-build-isolation -e "$PROJECT_ROOT"

ASTRO_TEXT_MODE=1 ASTROACCESS_OUTPUT_DIR="$PROJECT_ROOT/outputs" \
  "$VENV_DIR/bin/python" -m astroaccess.cli doctor

echo "Setup complete. Run: ./astro.sh"
