#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
mode=${1:-}
if [[ "$mode" == --offline-wheels && $# == 2 && -d "$2" ]]; then
    wheels=$(cd -- "$2" && pwd -P)
elif (( $# != 0 )) && [[ $# != 1 || "$mode" != --check ]]; then
    echo "Usage: ./install.sh [--check | --offline-wheels LOCAL_DIRECTORY]" >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX+x} && -z "$TOOL_PREFIX" ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-prody"}
if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
py=${PYTHON_BIN:-python}
if [[ "$py" == */* && "$py" != /* ]]; then py="$PWD/$py"; fi
cd "$(dirname "$0")"
version=$(sed -n 's/^prody==//p' requirements.txt)

available() {
    "$py" -B -c 'import sys
from importlib.metadata import version
raise SystemExit(version("prody") != sys.argv[1])' "$version" >/dev/null 2>&1
}

if [[ "$mode" == --offline-wheels ]]; then
    if [[ -e "$prefix" || -L "$prefix" ]]; then
        echo "Choose a new TOOL_PREFIX for --offline-wheels or use --check." >&2
        exit 1
    fi
    if ! compgen -G "$wheels/prody-$version-*.whl" >/dev/null; then
        echo "Provide a local ProDy $version wheel and its dependency wheels." >&2
        exit 1
    fi
    export CONDA_OFFLINE=true PIP_NO_INDEX=1 PIP_CONFIG_FILE=/dev/null
    conda create --offline -y -p "$prefix" --override-channels -c conda-forge python=3.12 pip
    py="$prefix/bin/python"
    "$py" -m pip --isolated --disable-pip-version-check install --no-index --no-cache-dir \
        --only-binary=:all: --find-links "$wheels" -r requirements.txt
    "$py" -m pip --isolated --disable-pip-version-check check
elif [[ -n ${TOOL_PREFIX:-} ]] || { (( $# == 0 )) && [[ -z ${PYTHON_BIN:-} ]] && ! available; }; then
    py="$prefix/bin/python"
    if [[ ! -x "$py" ]]; then
        if (( $# )) || [[ -e "$prefix" || -L "$prefix" ]]; then
            echo "The selected prefix has no Python interpreter." >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
            : "${https_proxy:?Set HTTPS_PROXY before downloading packages}"
            export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        conda create -y -p "$prefix" --override-channels -c conda-forge -c bioconda python=3.12 --file requirements.txt
    fi
    export PATH="$prefix/bin:$PATH"
fi
"$py" -B -c 'import sys, prody
if prody.__version__ != sys.argv[1]:
    raise SystemExit(f"Expected ProDy {sys.argv[1]}, imported {prody.__version__}")
print("ProDy", prody.__version__)' "$version"
"$py" -B test_api.py
