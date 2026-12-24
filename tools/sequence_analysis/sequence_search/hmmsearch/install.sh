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
    for program in "$python_bin" hmmbuild hmmsearch; do
        if ! command -v "$program" >/dev/null; then
            prefix="$HOME/.conda/envs/enzyme-hmmsearch"
            break
        fi
    done
fi
if [[ -n $prefix ]]; then
    if [[ $prefix != /* ]]; then prefix="$PWD/$prefix"; fi
    if [[ ! -x "$prefix/bin/python" || ! -x "$prefix/bin/hmmbuild" || ! -x "$prefix/bin/hmmsearch" ]]; then
        if $check_only; then
            echo "Missing Python or a HMMER executable in the selected environment" >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading HMMER}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        if [[ -d "$prefix/conda-meta" ]]; then
            conda install -y -p "$prefix" -c conda-forge -c bioconda 'python>=3.10' hmmer=3
        else
            conda create -y -p "$prefix" -c conda-forge -c bioconda python=3.11 pip hmmer=3
        fi
    fi
    [[ -x "$prefix/bin/python" && -x "$prefix/bin/hmmbuild" && -x "$prefix/bin/hmmsearch" ]] || exit 1
    export PATH="$prefix/bin:$PATH"
    python_bin="$prefix/bin/python"
fi

release=""
for program in hmmbuild hmmsearch; do
    command -v "$program"
    header=$("$program" -h)
    [[ $header =~ HMMER[[:space:]]+(3\.[^[:space:]]+) ]] || { echo "Expected HMMER 3.x" >&2; exit 1; }
    current=${BASH_REMATCH[1]}
    if [[ -n $release && $current != "$release" ]]; then
        echo "hmmbuild and hmmsearch use different releases" >&2
        exit 1
    fi
    release=$current
    echo "$program HMMER $release"
done
"$python_bin" -B "$(dirname "$0")/test_api.py"
