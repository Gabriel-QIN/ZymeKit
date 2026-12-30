#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-${TOOL_PREFIX:+$TOOL_PREFIX/bin/python}}"
PY="${PY:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  PY_BIN_DIR="$(dirname "$PY")"
  PATH="$PY_BIN_DIR:$PATH"
  command -v bakta >/dev/null 2>&1 || { echo "bakta not found on PATH" >&2; exit 1; }
  bakta --version >/dev/null
  "$PY" -B "$HERE/test_api.py"
  exit 0
fi

if [[ -z "${TOOL_PREFIX:-}" ]]; then
  echo "Usage: $0 --check  (or set TOOL_PREFIX=/path/to/env to install bakta)" >&2
  exit 1
fi

mamba create -y -p "$TOOL_PREFIX" -c conda-forge -c bioconda python=3.11 bakta pytest
"$TOOL_PREFIX/bin/bakta" --version
if [[ -n "${BAKTA_DB:-}" && ! -d "$BAKTA_DB" ]]; then
  "$TOOL_PREFIX/bin/bakta_db" download --output "$BAKTA_DB" --type light
fi
"$TOOL_PREFIX/bin/python" -B "$HERE/test_api.py"
