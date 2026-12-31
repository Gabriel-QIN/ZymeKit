#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-${TOOL_PREFIX:+$TOOL_PREFIX/bin/python}}"
PY="${PY:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  PY_BIN_DIR="$(dirname "$PY")"
  PATH="$PY_BIN_DIR:$PATH"
  "$PY" -B -c "import openff.toolkit, openff.interchange, openmm, rdkit; from openff.toolkit import ForceField; ForceField('openff-2.2.0.offxml')"
  "$PY" -B "$HERE/test_api.py"
  exit 0
fi

if [[ -z "${TOOL_PREFIX:-}" ]]; then
  echo "Usage: $0 --check  (or set TOOL_PREFIX=/path/to/env to install openff)" >&2
  exit 1
fi

mamba create -y -p "$TOOL_PREFIX" --override-channels -c conda-forge python=3.11 openff-toolkit openff-interchange openmm ambertools rdkit matplotlib
"$TOOL_PREFIX/bin/python" -B "$HERE/test_api.py"
