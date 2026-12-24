#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

python_bin=${PYTHON_BIN:-python3}
check_only=false
if (( $# )); then check_only=true; fi
prefix=${TOOL_PREFIX:-}
if [[ -z $prefix ]] && ! $check_only; then
    for program in "$python_bin" blastp; do
        if ! command -v "$program" >/dev/null; then
            prefix="$HOME/.conda/envs/enzyme-blastp"
            break
        fi
    done
fi
if [[ -n $prefix ]]; then
    if [[ $prefix != /* ]]; then prefix="$PWD/$prefix"; fi
    if [[ ! -x "$prefix/bin/python" || ! -x "$prefix/bin/blastp" ]]; then
        if $check_only; then
            echo "Missing Python or blastp in the selected environment" >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading BLAST+}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        if [[ -d "$prefix/conda-meta" ]]; then
            conda install -y -p "$prefix" -c conda-forge -c bioconda 'python>=3.10' blast=2
        else
            conda create -y -p "$prefix" -c conda-forge -c bioconda python=3.13 pip blast=2
        fi
    fi
    [[ -x "$prefix/bin/python" && -x "$prefix/bin/blastp" ]] || exit 1
    export PATH="$prefix/bin:$PATH"
    python_bin="$prefix/bin/python"
fi

command -v blastp
version=$(blastp -version)
echo "$version"
[[ $version =~ ^blastp:[[:space:]]+2\. ]] || { echo "Expected BLAST+ 2.x" >&2; exit 1; }
"$python_bin" -B "$(dirname "$0")/test_api.py"
