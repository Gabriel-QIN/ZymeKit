#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1

check_reader() {
    "$1" -B test_api.py
    "$1" -B -c 'import sys, mdtraj, biotite, numpy
print(f"BioEmu2 file reader passed on Python {sys.version.split()[0]} with MDTraj {mdtraj.__version__}, Biotite {biotite.__version__}, NumPy {numpy.__version__}")'
}

if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: bash install.sh [--check]" >&2
    exit 2
fi

python_bin=${PYTHON_BIN:-python}
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-bioemu2-reader"}
if [[ -n ${TOOL_PREFIX+x} && -z "$TOOL_PREFIX" ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
if [[ "$python_bin" == */* && "$python_bin" != /* ]]; then python_bin="$PWD/$python_bin"; fi
cd "$(dirname "$0")"

if [[ -z ${TOOL_PREFIX:-} ]] && {
    (( $# )) || [[ -n ${PYTHON_BIN:-} ]] || "$python_bin" -B -c 'import mdtraj, biotite, numpy' >/dev/null 2>&1
}; then
    check_reader "$python_bin"
    exit 0
fi
if [[ ! -x "$prefix/bin/python" ]]; then
    if (( $# )) || [[ -e "$prefix" ]]; then
        echo "The selected prefix has no Python interpreter." >&2
        exit 1
    fi
    if [[ ${CONDA_OFFLINE:-false} != true ]]; then
        export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
        : "${https_proxy:?Set HTTPS_PROXY to download Conda packages}"
        export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
    fi
    conda create -y -p "$prefix" --override-channels -c conda-forge python=3.11 pip --file requirements.txt
    "$prefix/bin/python" -m pip check
fi
check_reader "$prefix/bin/python"
