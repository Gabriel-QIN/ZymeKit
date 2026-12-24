#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )); then
    echo "Expected a single installation or verification mode." >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX:-} && "$TOOL_PREFIX" != /* ]]; then
    TOOL_PREFIX="$PWD/$TOOL_PREFIX"
fi
cd "$(dirname "$0")"
py=${PYTHON_BIN:-python3}
case "${1:-}" in
  --check)
    if [[ -n ${TOOL_PREFIX:-} ]]; then
        py="$TOOL_PREFIX/bin/python"
    fi ;;
  "")
    if [[ -n ${TOOL_PREFIX:-} ]]; then
        conda create -y -p "$TOOL_PREFIX" python=3.11 pip --no-default-packages
        py="$TOOL_PREFIX/bin/python"
    fi
    "$py" -m pip install -r requirements.txt
    "$py" -m pip check ;;
  *) echo "Usage: ./install.sh [--check]" >&2; exit 2 ;;
esac
"$py" -I -c 'import sys, torch, transformers, safetensors; print(sys.version.split()[0], "torch", torch.__version__, "transformers", transformers.__version__)'
"$py" -B - <<'PY'
import os
if os.environ.get("OPHREDA_DATA"):
    from api import bundle
    bundle()
PY
"$py" -B test_api.py
