#!/usr/bin/env bash
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  py="${TOOL_PREFIX}/bin/python"
else
  py="${PYTHON_BIN:-python3}"
fi

if [[ "${1:-}" == "--check" ]]; then
  "$py" -c "import torch, transformers, peft; print('torch', torch.__version__, 'transformers', transformers.__version__, 'peft', peft.__version__)"
  cd "$TOOL_DIR"
  "$py" -B test_api.py
  exit 0
fi

echo "Install torch, transformers and peft in your target environment, then set SAPROTDG_DATA and run: $0 --check"
