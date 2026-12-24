#!/usr/bin/env bash
set -euo pipefail

MODE="install"
if [[ "${1:-}" == "--check" ]]; then
  MODE="check"
fi

if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  PY="${TOOL_PREFIX}/bin/python"
else
  PY="${PYTHON_BIN:-python3}"
fi

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ "$MODE" == "check" ]]; then
  "$PY" -c "import torch, torch_geometric, esm, hydra, omegaconf, pandas, tqdm"
  "$PY" -B "${HERE}/test_api.py"
  exit 0
fi

"$PY" -m pip install -r "${HERE}/requirements.txt"
"$PY" -c "import torch, torch_geometric, esm, hydra, omegaconf, pandas, tqdm"
"$PY" -B "${HERE}/test_api.py"
