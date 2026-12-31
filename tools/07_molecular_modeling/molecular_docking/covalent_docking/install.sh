#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-${TOOL_PREFIX:+$TOOL_PREFIX/bin/python}}"
PY="${PY:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  "$PY" -c "import vina, meeko, rdkit, prody; print('vina', vina.__version__, 'meeko', meeko.__version__)"
  "$PY" -B "$HERE/test_api.py"
  exit 0
fi

if [[ -z "${TOOL_PREFIX:-}" ]]; then
  echo "Usage: $0 --check  (or set TOOL_PREFIX=/path/to/env to install meeko + vina)" >&2
  exit 1
fi

mamba create -y -p "$TOOL_PREFIX" --override-channels -c conda-forge python=3.11 pip numpy scipy rdkit
"$TOOL_PREFIX/bin/pip" install --no-cache-dir vina meeko prody gemmi
"$TOOL_PREFIX/bin/python" -B "$HERE/test_api.py"
