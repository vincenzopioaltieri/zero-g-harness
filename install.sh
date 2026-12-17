#!/usr/bin/env bash
# Cross-platform POSIX / Git-Bash entrypoint for zero-g-harness.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VER_CHECK="import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)"

run_if_valid_py() {
  if command -v "$1" >/dev/null 2>&1 && "$@" -c "$VER_CHECK" >/dev/null 2>&1; then
    return 0
  fi
  return 1
}

case "$(uname -s 2>/dev/null || echo "")" in
  MINGW*|MSYS*|CYGWIN*)
    # Probe py -3 first on Windows Git Bash to bypass MS Store python3.exe stub (exit 9009)
    if run_if_valid_py py -3; then exec py -3 "$REPO_DIR/install.py" "$@"; fi
    if run_if_valid_py python; then exec python "$REPO_DIR/install.py" "$@"; fi
    if run_if_valid_py python3; then exec python3 "$REPO_DIR/install.py" "$@"; fi
    ;;
  *)
    if run_if_valid_py python3; then exec python3 "$REPO_DIR/install.py" "$@"; fi
    if run_if_valid_py py -3; then exec py -3 "$REPO_DIR/install.py" "$@"; fi
    if run_if_valid_py python; then exec python "$REPO_DIR/install.py" "$@"; fi
    ;;
esac

echo "[ERR] Python 3.9+ is required (install Python 3.9+ and re-run)." >&2
exit 1
