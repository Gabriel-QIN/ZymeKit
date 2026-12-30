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
if (( $# == 0 )) && ! "$py" -B -c 'import rdkit, importlib.util; assert importlib.util.find_spec("rbc2") is not None' 2>/dev/null; then
    prefix="${prefix:-$HOME/.conda/envs/retrobiocat}"
    py="$prefix/bin/python"
    if [[ ! -x "$py" ]]; then
        conda create -y -p "$prefix" -c conda-forge python=3.10 pip
    fi
    "$py" -m pip install --no-cache-dir rdkit pandas "numpy<2" scipy scikit-learn networkx pyyaml openpyxl sqlalchemy tqdm six "setuptools<81"
    "$py" -m pip install --no-cache-dir --no-deps "git+https://github.com/willfinnigan/RetroBioCat-2.git"
fi
"$py" -B -c 'import sys, rdkit; sys.exit("Python 3.10+ is required.") if sys.version_info < (3, 10) else print(sys.version.split()[0], rdkit.__version__)'
"$py" -B "$here/test_api.py"
echo "retrobiocat checks passed."
