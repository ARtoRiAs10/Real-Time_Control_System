#!/usr/bin/env bash
# Sets up one shared virtual environment and installs every project's
# dependencies, then prints the exact command to launch each dashboard.
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$ROOT_DIR/venv"

echo "Creating shared virtual environment at $VENV_DIR ..."
python3 -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"

echo "Installing dependencies for all 7 projects (this may take a few minutes)..."
find "$ROOT_DIR" -name "requirements.txt" | while read -r req; do
  python3 -m pip install -q -r "$req"
done

echo ""
echo "All dependencies installed into $VENV_DIR"
echo "Activate it with:  source venv/bin/activate"
echo ""
echo "Run any project's dashboard (one at a time on the default port, or add --server.port XXXX):"
echo ""
find "$ROOT_DIR" -mindepth 2 -maxdepth 2 -type d | sort | while read -r proj; do
  rel="${proj#$ROOT_DIR/}"
  echo "  streamlit run \"$rel/streamlit_app.py\""
done
