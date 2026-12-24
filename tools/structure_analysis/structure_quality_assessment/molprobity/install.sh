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
python_bin=${PYTHON_BIN:-python}
if [[ -n ${TOOL_PREFIX:-} ]] || (( $# == 0 )); then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-molprobity"}
    if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
    python_bin="$prefix/bin/python"
    if (( $# == 0 )) && [[ ! -e "$prefix" ]]; then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before installing}"
        export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" --override-channels -c conda-forge python=3.10 pip cctbx-base=2024.8
    fi
    for exe in python molprobity.ramalyze molprobity.cbetadev molprobity.omegalyze; do
        if [[ ! -x "$prefix/bin/$exe" || ! -f "$prefix/bin/$exe" ]]; then
            echo "Missing executable in selected prefix: $prefix/bin/$exe" >&2
            exit 1
        fi
    done
    export PATH="$prefix/bin:$PATH"
fi
command -v molprobity.ramalyze
command -v molprobity.cbetadev
command -v molprobity.omegalyze
"$python_bin" -B "$root/test_api.py"
