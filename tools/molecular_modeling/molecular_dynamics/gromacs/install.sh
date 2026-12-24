#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX+x} && -z "$TOOL_PREFIX" ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-gromacs"}
if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
py=${PYTHON_BIN:-python}
if [[ "$py" == */* && "$py" != /* ]]; then py="$PWD/$py"; fi
cd "$(dirname "$0")"

available() {
  command -v gmx >/dev/null || return 1
  "$py" -B -c "import sys; sys.exit(sys.version_info < (3,10))" >/dev/null 2>&1
}

if [[ -n ${TOOL_PREFIX:-} ]] || { (( $# == 0 )) && [[ -z ${PYTHON_BIN:-} ]] && ! available; }; then
    py="$prefix/bin/python"
    if [[ ! -x "$py" ]]; then
        if (( $# )) || [[ -e "$prefix" ]]; then
            echo "The selected prefix has no Python interpreter." >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
            : "${https_proxy:?Set HTTPS_PROXY before downloading packages}"
            export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        conda create -y -p "$prefix" --override-channels -c conda-forge python=3.13 gromacs=2026.3
    fi
    export PATH="$prefix/bin:$PATH"
    if [[ ! -x "$prefix/bin/gmx" ]]; then
        echo "The selected prefix has no gmx executable." >&2
        exit 1
    fi
fi
command -v gmx
gmx --version
"$py" -B test_api.py
