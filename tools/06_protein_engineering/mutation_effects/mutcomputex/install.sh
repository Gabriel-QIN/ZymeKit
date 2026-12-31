#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import torch, timm, Bio, numpy, pandas" >/dev/null 2>&1
  echo "[OK] mutcomputex (Stability Oracle) dependencies available"
  exit 0
fi

python3 -m pip install -r "$(dirname "$0")/requirements.txt"
