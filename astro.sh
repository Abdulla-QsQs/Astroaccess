#!/usr/bin/env sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
VENV_PYTHON="$PROJECT_ROOT/.venv/bin/python"

if [ ! -x "$VENV_PYTHON" ]; then
  "$PROJECT_ROOT/setup.sh"
fi

ASTROACCESS_OUTPUT_DIR="$PROJECT_ROOT/outputs" \
  "$VENV_PYTHON" -m astroaccess.cli "$@"
