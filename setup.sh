#!/usr/bin/env bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "[ERROR] python3 not found. Please install Miniconda or Python 3.9+ first (see README.md)."
    exit 1
fi
"$PYTHON_BIN" "$SCRIPT_DIR/install.py" "$@"