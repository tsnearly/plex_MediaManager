#!/usr/bin/env zsh
# Helper script to "prime" the local project environment by sourcing
# the project's virtualenv activation script. Designed for interactive use
# in a zsh terminal.

# Determine repository root (directory containing this script)
REPO_DIR="$(cd "$(dirname "${0}")" && pwd)"
VENV_ACTIVATE="$REPO_DIR/test/.venv/bin/activate"

if [ -f "$VENV_ACTIVATE" ]; then
  echo "Sourcing virtualenv activation script: $VENV_ACTIVATE"
  # shellcheck disable=SC1091
  source "$VENV_ACTIVATE"
  echo "Virtualenv activated. Python: $(python -V 2>&1)"
else
  echo "No virtualenv activate script found at: $VENV_ACTIVATE"
  echo "If you have a virtualenv elsewhere, source its activate script manually, e.g."
  echo "  source /path/to/venv/bin/activate"
fi

echo "Environment primed. You can now run tests, e.g.: pytest -q"
