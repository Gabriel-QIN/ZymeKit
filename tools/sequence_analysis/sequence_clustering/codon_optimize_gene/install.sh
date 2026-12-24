#!/usr/bin/env bash
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-python3}"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  PY="${TOOL_PREFIX}/bin/python"
fi

if [[ "${1:-}" == "--check" ]]; then
  cd "$TOOL_DIR"
  "$PY" -B test_api.py
  echo "codon_optimize_gene: check OK"
  exit 0
fi

echo "codon_optimize_gene uses the Python standard library only. Run: $0 --check"
