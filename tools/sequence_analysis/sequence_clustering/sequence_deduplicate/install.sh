#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
here=$(cd "$(dirname "$0")" && pwd)
if [[ ${1:-} == --check ]]; then
    if [[ -n ${TOOL_PREFIX:-} ]]; then
        exec "$TOOL_PREFIX/bin/python" -B "$here/test_api.py"
    fi
    exec "${PYTHON_BIN:-python}" -B "$here/test_api.py"
fi
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-sequence_deduplicate"}
if [[ ! -x "$prefix/bin/python" ]]; then
    export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
    : "${https_proxy:?Set HTTPS_PROXY before creating the Conda environment}"
    export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
    conda create -y -p "$prefix" -c conda-forge --file "$here/requirements.txt"
fi
"$prefix/bin/python" -B "$here/test_api.py"
