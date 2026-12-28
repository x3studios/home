#!/usr/bin/env bash
# Start TurboSparx on macOS, Linux and ChromeOS (Linux container).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
# Finder and cron start with a small PATH; include common Homebrew and local locations.
export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
export SPARX_ROOT="$ROOT"
export TURBOSPARX_SCHEDULED=""

for arg in "$@"; do
  if [ "$arg" = "--scheduled" ]; then
    export TURBOSPARX_SCHEDULED=1
  fi
done

PYTHON_BIN=""
for candidate in python3.13 python3.12 python3.11 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; then
      PYTHON_BIN="$candidate"
      break
    fi
  fi
done

if [ -z "$PYTHON_BIN" ]; then
  echo "TurboSparx needs Python 3.11 or newer." >&2
  echo "Install Python 3.11+ (on Debian/ChromeOS Linux: sudo apt-get install -y python3 python3-venv) and run this launcher again." >&2
  if command -v zenity >/dev/null 2>&1; then
    zenity --error --title="TurboSparx" --text="TurboSparx needs Python 3.11 or newer. Install python3 and python3-venv, then run the launcher again." >/dev/null 2>&1 || true
  elif command -v notify-send >/dev/null 2>&1; then
    notify-send "TurboSparx" "TurboSparx needs Python 3.11 or newer." >/dev/null 2>&1 || true
  fi
  exit 1
fi

exec "$PYTHON_BIN" "$ROOT/launcher/unix/bootstrap.py" "$@"
