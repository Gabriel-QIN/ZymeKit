#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-${TOOL_PREFIX:+$TOOL_PREFIX/bin/python}}"
PY="${PY:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  PY_BIN_DIR="$(dirname "$PY")"
  PATH="$PY_BIN_DIR:$PATH"
  command -v antechamber >/dev/null 2>&1 || { echo "antechamber not found on PATH" >&2; exit 1; }
  command -v parmchk2 >/dev/null 2>&1 || { echo "parmchk2 not found on PATH" >&2; exit 1; }
  command -v tleap >/dev/null 2>&1 || { echo "tleap not found on PATH" >&2; exit 1; }
  "$PY" -B "$HERE/test_api.py"
  exit 0
fi

if [[ -z "${TOOL_PREFIX:-}" ]]; then
  echo "Usage: $0 --check  (or set TOOL_PREFIX=/path/to/env to install ambertools)" >&2
  exit 1
fi

conda install -y -p "$TOOL_PREFIX" -c conda-forge ambertools parmed numpy matplotlib
"$TOOL_PREFIX/bin/python" -B "$HERE/test_api.py"
