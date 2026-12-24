#!/usr/bin/env bash
set -euo pipefail

py="${PYTHON_BIN:-python3}"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  py="${TOOL_PREFIX}/bin/python"
fi

if [[ "${1:-}" == "--check" ]]; then
  "$py" -c "import torch, numpy, pandas"
  "$py" -B test_api.py
  exit 0
fi

echo "Install dependencies from requirements.txt into your Python environment, then set UNZIPRO_DATA to the unZipro directory."
