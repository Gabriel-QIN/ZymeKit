#!/usr/bin/env bash
set -euo pipefail
export CUDA_VISIBLE_DEVICES="" PYTHONNOUSERSITE=1
here=$(cd "$(dirname "$0")" && pwd)

if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: bash install.sh [--check]" >&2
    exit 2
fi
python_bin=${PYTHON_BIN:-python}
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-fetch-pdb"}
if [[ -n ${TOOL_PREFIX:-} ]] || {
    [[ ${1:-} != --check && -z ${PYTHON_BIN:-} ]] && ! "$python_bin" -B -c 'import gemmi' >/dev/null 2>&1
}; then
    if [[ ${1:-} != --check && ! -x "$prefix/bin/python" ]]; then
        export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
        : "${https_proxy:?Set HTTPS_PROXY for Conda package downloads}"
        export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" --override-channels -c conda-forge --file "$here/requirements.txt"
    fi
    python_bin="$prefix/bin/python"
fi
"$python_bin" -B "$here/test_api.py"
"$python_bin" -B -c 'import gemmi, platform
print(f"RCSB offline checks passed with Python {platform.python_version()} and Gemmi {gemmi.__version__}")'
