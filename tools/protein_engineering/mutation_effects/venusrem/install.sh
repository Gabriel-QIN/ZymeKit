#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import torch, transformers, prosst, joblib, Bio" >/dev/null 2>&1
  echo "[OK] venusrem dependencies available"
  exit 0
fi

python3 -m pip install -r "$(dirname "$0")/requirements.txt"
