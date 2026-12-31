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
if (( $# == 0 )) && ! "$py" -B -c 'import torch, transformers, sentencepiece' 2>/dev/null; then
    prefix="${prefix:-$HOME/.conda/envs/deepstabp}"
    py="$prefix/bin/python"
    if [[ ! -x "$py" ]]; then
        conda create -y -p "$prefix" -c conda-forge python=3.10 pip
    fi
    "$prefix/bin/pip" install --no-cache-dir -r "$here/requirements.txt"
fi
"$py" -B -c 'import sys, torch, transformers, sentencepiece; sys.exit("Python 3.10+ is required.") if sys.version_info < (3, 10) else print(sys.version.split()[0])'
"$py" -B "$here/test_api.py"
echo "deepstabp checks passed."
