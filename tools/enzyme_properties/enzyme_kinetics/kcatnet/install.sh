#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import torch, torch_geometric, torch_scatter, esm, transformers, rdkit" >/dev/null 2>&1
  echo "[OK] kcatnet dependencies available"
  exit 0
fi
python3 -m pip install -r "$(dirname "$0")/requirements.txt"
