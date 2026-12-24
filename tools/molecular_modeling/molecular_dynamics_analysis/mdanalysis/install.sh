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
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-mdanalysis"}
if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
py=${PYTHON_BIN:-python}
if [[ "$py" == */* && "$py" != /* ]]; then py="$PWD/$py"; fi
cd "$(dirname "$0")"

available() {
  "$py" -B -c 'from importlib.metadata import version
raise SystemExit(version("MDAnalysis") != "2.11.0")' >/dev/null 2>&1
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
        conda create -y -p "$prefix" --override-channels -c conda-forge python=3.13 pip
        if [[ ${CONDA_OFFLINE:-false} == true ]]; then export PIP_NO_INDEX=1; fi
        "$py" -m pip install -r requirements.txt
    fi
    export PATH="$prefix/bin:$PATH"
fi
"$py" -B -c 'from importlib.metadata import version
print("MDAnalysis", version("MDAnalysis"))'
"$py" -B test_api.py
