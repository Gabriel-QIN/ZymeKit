#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import pyrodigal"
  echo "[OK] pyrodigal available"
  exit 0
fi
python3 -m pip install -r "$(dirname "$0")/requirements.txt"
