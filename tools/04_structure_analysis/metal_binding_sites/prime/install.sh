#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--check" ]]; then
  if command -v prime >/dev/null 2>&1; then
    echo "[OK] prime executable found: $(command -v prime)"
    exit 0
  fi
  echo "[MISSING] prime executable not found. Install via: pip install prime-metal"
  exit 1
fi

export HTTPS_PROXY="${HTTPS_PROXY:-http://127.0.0.1:7898}"
export HTTP_PROXY="${HTTP_PROXY:-http://127.0.0.1:7898}"
python3 -m pip install prime-metal
