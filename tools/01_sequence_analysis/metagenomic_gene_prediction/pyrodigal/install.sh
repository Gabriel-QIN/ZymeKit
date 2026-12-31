#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--check" ]]; then
  if python3 -c "import pyrodigal; print(pyrodigal.__version__)" >/dev/null 2>&1; then
    echo "[OK] pyrodigal Python package is available"
    exit 0
  fi
  echo "[MISSING] pyrodigal Python package not found. Install via: pip install pyrodigal"
  exit 1
fi

export HTTPS_PROXY="${HTTPS_PROXY:-http://127.0.0.1:7898}"
export HTTP_PROXY="${HTTP_PROXY:-http://127.0.0.1:7898}"
python3 -m pip install -r "$(dirname "$0")/requirements.txt"
