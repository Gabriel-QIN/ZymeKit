#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import torch, numpy"
  echo "[OK] torch and numpy available for Merizo Domain Split"
  exit 0
fi
python3 -m pip install -r "$(dirname "$0")/requirements.txt"
