#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  "$PYTHON_BIN" -c "
import json
from api import inspect_assets
status = inspect_assets('easy')
print(json.dumps(status, indent=2))
raise SystemExit(0 if status['ready'] else 1)
"
  exit $?
fi

echo "CARE/CREEP wrapper reuses local checkpoints configured via CARE_SOURCE_DIR, CARE_WEIGHTS_DIR, CARE_RXNFP_DIR, and CARE_DATA_DIR."
echo "Run 'bash install.sh --check' to inspect asset readiness."
