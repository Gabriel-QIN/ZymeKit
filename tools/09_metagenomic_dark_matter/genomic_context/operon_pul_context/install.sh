#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import re, json"
  echo "[OK] operon_pul_context stdlib dependencies available"
  exit 0
fi
