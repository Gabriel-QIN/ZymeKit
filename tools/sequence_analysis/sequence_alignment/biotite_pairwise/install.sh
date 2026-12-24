#!/usr/bin/env bash
set -euo pipefail
tool_dir=$(dirname "$0")
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
python_bin=${PYTHON_BIN:-python}
prefix=${TOOL_PREFIX:-}
if [[ -n $prefix && $prefix != /* ]]; then prefix="$PWD/$prefix"; fi
has_biotite() {
    "$1" -B -c 'from importlib.metadata import version; import sys; sys.exit(version("biotite") != "2.0.0")' 2>/dev/null
}
if [[ -z $prefix && $# == 0 ]] && ! has_biotite "$python_bin"; then
    prefix="$HOME/.conda/envs/enzyme-biotite_pairwise"
fi
if [[ -n $prefix ]]; then
    python_bin="$prefix/bin/python"
    if (( $# == 0 )) && ! has_biotite "$python_bin"; then
        if [[ ${CONDA_OFFLINE:-false} == true ]]; then
            export PIP_NO_INDEX=1
        else
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading Biotite}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        if [[ ! -x "$python_bin" ]]; then
            conda create -y -p "$prefix" -c conda-forge python=3.13 pip
        fi
        "$python_bin" -m pip install -r "$tool_dir/requirements.txt"
    fi
fi
has_biotite "$python_bin" || { echo "Python with biotite==2.0.0 is required" >&2; exit 1; }
"$python_bin" -B -c 'import biotite; print("Biotite", biotite.__version__)'
"$python_bin" -B "$tool_dir/test_api.py"
