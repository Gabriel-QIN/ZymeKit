#!/usr/bin/env bash
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  py="${TOOL_PREFIX}/bin/python"
else
  py="${PYTHON_BIN:-python3}"
fi

if [[ "${1:-}" == "--check" ]]; then
  "$py" -c "import Bio, pandas, numpy, protflow, openbabel; print('protflow', getattr(protflow, '__file__', 'ok'))"
  cd "$TOOL_DIR"
  "$py" -B test_api.py
  exit 0
fi

echo "Install requirements.txt in a Python >=3.11 environment, clone mabr3112/riff_diff_protflow, set RIFF_DIFF_DATA, and run: $0 --check"
