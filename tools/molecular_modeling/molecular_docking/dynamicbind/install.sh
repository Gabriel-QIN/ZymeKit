#!/usr/bin/env bash
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  py="${TOOL_PREFIX}/bin/python"
else
  py="${PYTHON_BIN:-python3}"
fi

if [[ "${1:-}" == "--check" ]]; then
  "$py" -c "import torch, torch_geometric, e3nn, rdkit, Bio, esm, spyrmsd; print('torch', torch.__version__, 'cuda', torch.cuda.is_available(), 'pyg', torch_geometric.__version__)"
  cd "$TOOL_DIR"
  "$py" -B test_api.py
  exit 0
fi

echo "Install requirements.txt (CUDA PyTorch + PyG + e3nn + rdkit + fair-esm), download workdir.zip from Zenodo into DYNAMICBIND_DATA/workdir/, set DYNAMICBIND_DATA, and run: $0 --check"
