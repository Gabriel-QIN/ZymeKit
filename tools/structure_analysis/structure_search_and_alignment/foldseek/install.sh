#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
if [[ -v TOOL_PREFIX && -z ${TOOL_PREFIX:-} ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
root=$(cd "$(dirname "$0")" && pwd)
python_bin=${PYTHON_BIN:-python3}
if [[ -n ${TOOL_PREFIX:-} ]] || { (( $# == 0 )) && ! command -v foldseek >/dev/null; }; then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-foldseek"}
    if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
    python_bin="$prefix/bin/python"
    if (( $# == 0 )) && [[ ! -e "$prefix" ]]; then
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before installing}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        conda create -y -p "$prefix" --override-channels -c conda-forge -c bioconda python=3.11 foldseek=10.941cd33
    fi
    for exe in python foldseek; do
        if [[ ! -x "$prefix/bin/$exe" || ! -f "$prefix/bin/$exe" ]]; then
            echo "Missing executable in selected prefix: $prefix/bin/$exe" >&2
            exit 1
        fi
    done
    export PATH="$prefix/bin:$PATH"
fi
foldseek version
"$python_bin" -B "$root/test_api.py"
