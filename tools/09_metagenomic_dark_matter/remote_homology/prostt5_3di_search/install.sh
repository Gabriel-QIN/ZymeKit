#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import torch, transformers"
  echo "[OK] torch and transformers available for ProstT5"
  exit 0
fi
python3 -m pip install -r "$(dirname "$0")/requirements.txt"
