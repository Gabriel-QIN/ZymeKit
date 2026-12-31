#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  if [[ -n "${TOOL_PREFIX:-}" ]]; then
    export PATH="$TOOL_PREFIX/bin:$PATH"
    if [[ -d "$TOOL_PREFIX/lib" ]]; then
      export LD_LIBRARY_PATH="$TOOL_PREFIX/lib:${LD_LIBRARY_PATH:-}"
    fi
  fi
  command -v caverdock >/dev/null 2>&1 || { echo "caverdock not found on PATH" >&2; exit 1; }
  command -v mpirun >/dev/null 2>&1 || { echo "mpirun not found on PATH" >&2; exit 1; }
  "$PY" -B "$HERE/test_api.py"
  exit 0
fi

if [[ -z "${TOOL_PREFIX:-}" ]]; then
  echo "Usage: $0 --check  (or set TOOL_PREFIX=/path/to/caverdock to install CaverDock 1.2)" >&2
  exit 1
fi

URL="${CAVERDOCK_URL:-https://loschmidt.chemi.muni.cz/static/releases/caverdock/1.2/caverdock-1.2-ubuntu22.04.tar.gz}"
mkdir -p "$TOOL_PREFIX"
TMP_TAR="$(mktemp /tmp/caverdock.XXXXXX.tar.gz)"
trap 'rm -f "$TMP_TAR"' EXIT
curl -fSL "$URL" -o "$TMP_TAR"
tar -xzf "$TMP_TAR" -C "$TOOL_PREFIX" --strip-components=1

export PATH="$TOOL_PREFIX/bin:$PATH"
if [[ -d "$TOOL_PREFIX/lib" ]]; then
  export LD_LIBRARY_PATH="$TOOL_PREFIX/lib:${LD_LIBRARY_PATH:-}"
fi
"$PY" -B "$HERE/test_api.py"
