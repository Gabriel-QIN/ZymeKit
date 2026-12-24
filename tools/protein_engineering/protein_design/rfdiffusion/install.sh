#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-python3}"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  PY="${TOOL_PREFIX}/bin/python"
fi

if [[ "${1:-}" == "--check" ]]; then
  "$PY" -B -c "import torch, hydra, omegaconf, numpy; print('rfdiffusion env ok')"
  cd "$SCRIPT_DIR"
  "$PY" -B test_api.py
  exit 0
fi

echo "Install RFdiffusion inside a dedicated Conda environment (e.g., SE3nv) and set RFDIFFUSION_DATA to the repository root."
echo "Then verify with: PYTHON_BIN=/path/to/SE3nv/bin/python RFDIFFUSION_DATA=/path/to/RFdiffusion bash install.sh --check"
