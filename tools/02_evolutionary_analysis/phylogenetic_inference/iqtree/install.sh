#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo 'Usage: ./install.sh [--check]' >&2
    exit 2
fi
root=$(cd "$(dirname "$0")" && pwd)
python_bin=${PYTHON_BIN:-python3}
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-iqtree"}
if [[ -n ${TOOL_PREFIX:-} ]] || { (( $# == 0 )) && ! command -v iqtree >/dev/null; }; then
    [[ "$prefix" == /* ]] || prefix="$PWD/$prefix"
    if [[ ! -x "$prefix/bin/python" || ! -x "$prefix/bin/iqtree" ]]; then
        if (( $# )) || [[ -e "$prefix" ]]; then
            echo 'Expected an existing prefix with Python and iqtree, or an unused TOOL_PREFIX for installation.' >&2
            exit 1
        fi
        export https_proxy="${https_proxy:-${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before downloading IQ-TREE}"
        export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge -c bioconda python=3.13 pip iqtree=3.1.4
    fi
    export PATH="$prefix/bin:$PATH"
    python_bin="$prefix/bin/python"
fi
command -v iqtree
version=$(iqtree --version 2>&1)
printf '%s\n' "$version"
[[ $version == *'IQ-TREE version 3.'* ]] || { echo 'Expected IQ-TREE 3.x.' >&2; exit 1; }
"$python_bin" -B "$root/test_api.py"
