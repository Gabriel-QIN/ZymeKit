#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1
if (( $# > 1 )) || [[ -n ${1:-} && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

python_bin=${PYTHON_BIN:-python}
prefix=${TOOL_PREFIX:-}
if [[ ${1:-} != --check ]]; then
    prefix=${prefix:-"$HOME/.conda/envs/enzyme-enzymecage"}
    if [[ ! -x "$prefix/bin/python" ]]; then
        if [[ -e "$prefix" || -L "$prefix" ]]; then
            echo "No Python in the selected prefix. Choose an unused TOOL_PREFIX." >&2
            exit 1
        fi
        export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
        : "${https_proxy:?Set HTTPS_PROXY before downloading packages}"
        export http_proxy="$https_proxy" no_proxy='' NO_PROXY=''
        conda create -y -p "$prefix" -c conda-forge python=3.11 pip
        "$prefix/bin/python" -m pip install -r "$(dirname "$0")/requirements.txt"
    fi
fi
if [[ -n "$prefix" ]]; then
    python_bin="$prefix/bin/python"
fi
"$python_bin" -c 'import sys; print(sys.version); sys.exit(sys.version_info < (3, 10))'
"$python_bin" -B "$(dirname "$0")/test_api.py"
