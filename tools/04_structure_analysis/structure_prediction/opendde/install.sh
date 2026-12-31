#!/usr/bin/env bash
set -euo pipefail

TOOL_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
    py="${TOOL_PREFIX}/bin/python"
else
    py="${PYTHON_BIN:-python3}"
fi

check_imports() {
    "$py" -B -c "
import torch, opendde, click, scipy, pandas, rdkit, Bio, biotite, sklearn, pydantic, optree, numpy, networkx
print('opendde:', opendde.__file__)
print('torch:', torch.__version__, 'cuda_available:', torch.cuda.is_available())
"
}

if [[ "${1:-}" == "--check" ]]; then
    check_imports
    (cd "$TOOL_DIR" && "$py" -B test_api.py)
    exit 0
fi

echo "Installing OpenDDE v1.2.0 (Apache-2.0) dependencies into $py..."
"$py" -m pip install --no-cache-dir -r "$TOOL_DIR/requirements.txt"
check_imports
