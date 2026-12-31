#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

if [[ -n ${TOOL_PREFIX:-} && "$TOOL_PREFIX" != /* ]]; then
    TOOL_PREFIX="$PWD/$TOOL_PREFIX"
fi
root=$(cd "$(dirname "$0")" && pwd)
py="${PYTHON_BIN:-python3}"
if [[ -n ${TOOL_PREFIX:-} ]]; then
    py="$TOOL_PREFIX/bin/python"
    export PATH="$TOOL_PREFIX/bin:$PATH"
fi

if (( $# == 0 )) && { [[ -n ${TOOL_PREFIX:-} ]] || ! "$py" -B "$root/test_api.py" >/dev/null 2>&1; }; then
    prefix="${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-grasp}"
    py="$prefix/bin/python"
    if [[ ! -x "$py" ]]; then
        if [[ -e "$prefix" ]]; then
            echo "No Python executable in $prefix. Choose an unused TOOL_PREFIX." >&2
            exit 1
        fi
        export https_proxy="${https_proxy:-${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before downloading}"
        export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge python=3.11 openjdk=17 maven matplotlib jsonschema
    fi
    export PATH="$prefix/bin:$PATH"
fi

java -version
"$py" -B "$root/test_api.py"
echo "GRASP verified with $py"
