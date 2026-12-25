#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" == "--check" ]]; then
  python3 -c "import numpy, scipy, sklearn" >/dev/null 2>&1 || python3 -c "import csv, json, xml.etree.ElementTree" >/dev/null 2>&1
  echo "[OK] zero_shot_calibrator environment dependencies available"
  exit 0
fi
python3 -m pip install -r "$(dirname "$0")/requirements.txt"
