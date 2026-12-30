#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
py="${PYTHON_BIN:-python3}"
prefix="${TOOL_PREFIX:-}"
if [[ -n "$prefix" ]]; then
    py="$prefix/bin/python"
fi
"$py" -B -c 'import sys; sys.exit("Python 3.10+ is required.") if sys.version_info < (3, 10) else print(sys.version.split()[0])'
if [[ $# == 0 ]] && ! command -v deeploc2 >/dev/null 2>&1; then
    echo "DeepLoc 2.1 is license-gated by DTU Health Tech and cannot be downloaded automatically." >&2
    echo "Request the official archive at https://services.healthtech.dtu.dk/services/DeepLoc-2.1/ and run: pip install DeepLoc-2.1.0.tar.gz" >&2
    exit 1
fi
"$py" -B "$here/test_api.py"
echo "deeploc2 checks passed."
