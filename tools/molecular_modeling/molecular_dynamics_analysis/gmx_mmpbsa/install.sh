#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-${TOOL_PREFIX:+$TOOL_PREFIX/bin/python}}"
PY="${PY:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  PY_BIN_DIR="$(dirname "$PY")"
  PATH="$PY_BIN_DIR:$PATH"
  command -v gmx_MMPBSA >/dev/null 2>&1 || { echo "gmx_MMPBSA not found on PATH" >&2; exit 1; }
  command -v gmx >/dev/null 2>&1 || { echo "gmx not found on PATH" >&2; exit 1; }
  gmx_MMPBSA --version >/dev/null
  "$PY" -B "$HERE/test_api.py"
  exit 0
fi

if [[ -z "${TOOL_PREFIX:-}" ]]; then
  echo "Usage: $0 --check  (or set TOOL_PREFIX=/path/to/env to install gmx_MMPBSA)" >&2
  exit 1
fi

mamba create -y -p "$TOOL_PREFIX" -c conda-forge -c bioconda python=3.11 gmx_mmpbsa ambertools gromacs pytest
"$TOOL_PREFIX/bin/gmx_MMPBSA" --version
"$TOOL_PREFIX/bin/python" -B "$HERE/test_api.py"
