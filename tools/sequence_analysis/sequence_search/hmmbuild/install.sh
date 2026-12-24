#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES=''
python_bin=${PYTHON_BIN:-python3}
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-hmmer"}
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX:-} ]] || {
    [[ ${1:-} != --check ]] && ! command -v hmmbuild >/dev/null
}; then
    if [[ ${1:-} != --check && ! -e "$prefix" ]]; then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY to download Conda packages}"
        export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge -c bioconda --file "$here/requirements.txt"
    fi
    [[ -x "$prefix/bin/python" && -x "$prefix/bin/hmmbuild" ]] || {
        echo "Select a new prefix or one with Python and hmmbuild." >&2
        exit 1
    }
    export PATH="$prefix/bin:$PATH"
    python_bin="$prefix/bin/python"
fi
version=$(hmmbuild -h | sed -n '2p')
[[ $version == "# HMMER 3."* ]] || { echo "Expected HMMER 3." >&2; exit 1; }
printf '%s\n' "$version"
"$python_bin" -B "$here/test_api.py"
