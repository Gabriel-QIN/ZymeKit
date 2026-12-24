#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

# Resolve a relative prefix before changing to the reader directory.
if [[ -n ${TOOL_PREFIX:-} && "$TOOL_PREFIX" != /* ]]; then
    TOOL_PREFIX="$PWD/$TOOL_PREFIX"
fi
cd "$(dirname "$0")"
py="${PYTHON_BIN:-python3}"
if [[ -n ${TOOL_PREFIX:-} ]]; then
    py="$TOOL_PREFIX/bin/python"
fi

if (( $# == 0 )) && { [[ -n ${TOOL_PREFIX:-} ]] || ! "$py" -B test_api.py >/dev/null 2>&1; }; then
    prefix="${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-eggnog_mapper-reader}"
    py="$prefix/bin/python"
    if [[ ! -x "$py" ]]; then
        if [[ -e "$prefix" ]]; then
            echo "No Python executable in $prefix. Choose an unused TOOL_PREFIX." >&2
            exit 1
        fi
        export https_proxy="${https_proxy:-${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before downloading}"
        export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge -c bioconda python=3.10 eggnog-mapper=2.1.15
    fi
fi

"$py" -B --version
"$py" -B test_api.py
echo "Reader verified with $py"
