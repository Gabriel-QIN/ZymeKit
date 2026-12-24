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
if [[ -z $prefix && $# == 0 ]]; then
    if [[ -x "$HOME/.conda/envs/enzyme-mafft/bin/mafft" ]] || ! command -v mafft >/dev/null || ! command -v "$python_bin" >/dev/null; then
        prefix="$HOME/.conda/envs/enzyme-mafft"
    fi
fi
if [[ -n $prefix ]]; then
    python_bin="$prefix/bin/python"
    if [[ ! -x "$python_bin" || ! -x "$prefix/bin/mafft" ]]; then
        if (( $# )); then
            echo "Missing Python or mafft in the selected environment" >&2
            exit 1
        fi
        if [[ ${CONDA_OFFLINE:-false} != true ]]; then
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading MAFFT}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        fi
        action=create
        if [[ -d "$prefix/conda-meta" ]]; then action=install; fi
        conda "$action" -y -p "$prefix" -c conda-forge -c bioconda python=3.13 mafft=7
    fi
    [[ -x "$python_bin" && -x "$prefix/bin/mafft" ]] || exit 1
    export PATH="$prefix/bin:$PATH"
fi
command -v mafft
version=$(mafft --version 2>&1)
echo "$version"
[[ $version =~ (^|[[:space:]])v?7\. ]] || { echo "Expected MAFFT 7.x" >&2; exit 1; }
"$python_bin" -B "$tool_dir/test_api.py"
