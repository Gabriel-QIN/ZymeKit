#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  "$PYTHON_BIN" -c "
import json
from api import inspect_assets
status = inspect_assets()
print(json.dumps(status, indent=2))
raise SystemExit(0 if status['ready'] else 1)
"
  exit $?
fi

echo "ReactZyme wrapper checks local assets via REACTZYME_SOURCE_DIR, REACTZYME_ENCODER_DIR, REACTZYME_CHECKPOINT, and REACTZYME_DATA_DIR."
echo "Run 'bash install.sh --check' to inspect asset readiness."
