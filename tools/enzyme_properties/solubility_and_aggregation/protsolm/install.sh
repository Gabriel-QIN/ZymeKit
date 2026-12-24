#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-${TOOL_PREFIX:+$TOOL_PREFIX/bin/python}}"
PY="${PY:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  "$PY" -B -c "import torch, transformers, torch_geometric, Bio, biotite, scipy, numpy"
  "$PY" -B "$HERE/test_api.py"
  exit 0
fi

if [[ -z "${TOOL_PREFIX:-}" ]]; then
  echo "Usage: $0 --check  (or set TOOL_PREFIX=/path/to/env to install requirements)" >&2
  exit 1
fi

"$TOOL_PREFIX/bin/python" -m pip install -r "$HERE/requirements.txt"
"$TOOL_PREFIX/bin/python" -B "$HERE/test_api.py"
