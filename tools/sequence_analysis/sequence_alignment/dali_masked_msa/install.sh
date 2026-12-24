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
if (( $# == 0 )) && ! "$py" -B -c 'import sys; sys.exit(sys.version_info < (3,10))' 2>/dev/null; then
    prefix="${prefix:-$HOME/.conda/envs/enzyme-dali_masked_msa}"
    py="$prefix/bin/python"
    if [[ ! -x "$py" ]]; then
        if [[ -e "$prefix" ]]; then
            echo "Select a new TOOL_PREFIX or an existing Python 3.10+ environment." >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            export https_proxy="${https_proxy:-${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading packages}"
            export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        conda create -y -p "$prefix" -c conda-forge --file "$here/requirements.txt"
    fi
fi
"$py" -B -c 'import sys; sys.exit("Python 3.10+ is required.") if sys.version_info < (3, 10) else print(sys.version.split()[0])'
"$py" -B -S "$here/test_api.py"
echo "dali_masked_msa file checks passed."
