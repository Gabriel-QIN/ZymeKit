#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import math, csv, json"
  echo "[OK] dark_matter_novelty_auditor stdlib dependencies available"
  exit 0
fi
