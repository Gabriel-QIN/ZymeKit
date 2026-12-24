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
    for program in "$python_bin" mmseqs; do
        if ! command -v "$program" >/dev/null; then
            prefix="$HOME/.conda/envs/enzyme-mmseqs"
            break
        fi
    done
fi
if [[ -n $prefix ]]; then
    if [[ $prefix != /* ]]; then prefix="$PWD/$prefix"; fi
    if [[ ! -x "$prefix/bin/python" || ! -x "$prefix/bin/mmseqs" ]]; then
        if $check_only; then
            echo "Missing Python or mmseqs in the selected environment" >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading MMseqs2}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        if [[ -d "$prefix/conda-meta" ]]; then
            conda install -y -p "$prefix" -c conda-forge -c bioconda 'python>=3.10' mmseqs2
        else
            conda create -y -p "$prefix" -c conda-forge -c bioconda python=3.11 pip mmseqs2
        fi
    fi
    [[ -x "$prefix/bin/python" && -x "$prefix/bin/mmseqs" ]] || exit 1
    export PATH="$prefix/bin:$PATH"
    python_bin="$prefix/bin/python"
fi

command -v mmseqs
version=$(mmseqs version)
echo "$version"
# Distributions may print a numbered release or an upstream Git revision.
[[ $version =~ ^([[:digit:]]+[.-][[:alnum:]]+|[[:xdigit:]]{7,40}) ]] || { echo "Missing MMseqs2 version" >&2; exit 1; }
"$python_bin" -B "$(dirname "$0")/test_api.py"
