#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo 'Usage: ./install.sh [--check]' >&2
    exit 2
fi
root=$(cd "$(dirname "$0")" && pwd)
python_bin=${PYTHON_BIN:-python3}
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-fasttree"}
if [[ -n ${TOOL_PREFIX:-} ]] || { (( $# == 0 )) && ! command -v FastTree >/dev/null; }; then
    [[ "$prefix" == /* ]] || prefix="$PWD/$prefix"
    if [[ ! -x "$prefix/bin/python" || ! -x "$prefix/bin/FastTree" ]]; then
        if (( $# )) || [[ -e "$prefix" ]]; then
            echo 'Expected an existing prefix with Python and FastTree, or an unused TOOL_PREFIX for installation.' >&2
            exit 1
        fi
        export https_proxy="${https_proxy:-${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before downloading FastTree}"
        export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge -c bioconda python=3.13 pip fasttree=2.2.0
    fi
    export PATH="$prefix/bin:$PATH"
    python_bin="$prefix/bin/python"
fi
command -v FastTree
help_text=$(FastTree -help 2>&1)
printf '%s\n' "${help_text%%$'\n'*}"
[[ "$help_text" == *'FastTree 2.'* ]] || { echo 'Expected FastTree 2.x.' >&2; exit 1; }
"$python_bin" -B "$root/test_api.py"
