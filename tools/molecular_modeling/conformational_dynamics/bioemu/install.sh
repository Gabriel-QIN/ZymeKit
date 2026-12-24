#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX+x} && -z "$TOOL_PREFIX" ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-bioemu-fasta"}
if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
py=${PYTHON_BIN:-python3}
if [[ "$py" == */* && "$py" != /* ]]; then py="$PWD/$py"; fi
cd "$(dirname "$0")"
if [[ -n ${TOOL_PREFIX:-} ]] || {
    (( $# == 0 )) && [[ -z ${PYTHON_BIN:-} ]] && ! "$py" -B -c 'import Bio' >/dev/null 2>&1
}; then
    py="$prefix/bin/python"
    if [[ ! -x "$py" ]]; then
        if (( $# )) || [[ -e "$prefix" ]]; then
            echo "The selected prefix has no Python interpreter." >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            export https_proxy="${https_proxy:-${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading packages}"
            export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        conda create -y -p "$prefix" -c conda-forge --file requirements.txt
    fi
fi
"$py" -B -c 'import Bio, platform; print("Python", platform.python_version(), "Biopython", Bio.__version__)'
"$py" -B test_api.py
echo "BioEmu FASTA reader checks passed."
