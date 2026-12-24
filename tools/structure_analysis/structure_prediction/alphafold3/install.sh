#!/usr/bin/env bash
set -euo pipefail
if [[ -v TOOL_PREFIX && -z ${TOOL_PREFIX:-} ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo 'Usage: bash install.sh [--check]' >&2
    exit 2
fi
export PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1
tool_dir="$(cd "$(dirname "$0")" && pwd)"
python_bin=${PYTHON_BIN:-python}
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-alphafold3"}
if [[ -n ${TOOL_PREFIX:-} ]]; then
    python_bin="$prefix/bin/python"
fi

# Use only the SDK version corresponding to the bundled source record.
check_sdk() {
    "$1" -B -c 'from importlib.metadata import version
import sys
v = version("alphafold3")
if v != "3.0.0":
    sys.exit(f"Expected AlphaFold 3.0.0, found {v}.")
print("AlphaFold", v)'
}

if [[ ${1:-} != --check ]] && ! check_sdk "$python_bin" >/dev/null 2>&1; then
    python_bin="$prefix/bin/python"
    if ! check_sdk "$python_bin" >/dev/null 2>&1; then
        : "${ALPHAFOLD3_SDK:?Supply an authorized local alphafold3-3.0.0 wheel}"
        wheel="$ALPHAFOLD3_SDK"
        if [[ ! -f "$wheel" || ${wheel##*/} != alphafold3-3.0.0-*.whl ]]; then
            echo "Expected a local alphafold3-3.0.0 wheel." >&2
            exit 1
        fi
        if [[ -e "$prefix" ]]; then
            echo "Choose a new TOOL_PREFIX or an existing AlphaFold 3.0.0 environment." >&2
            exit 1
        fi
        export https_proxy="${https_proxy:-${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY for package downloads}"
        export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge python=3.11 pip
        "$python_bin" -m pip install --constraint "$tool_dir/requirements.txt" "$wheel"
    fi
fi
"$python_bin" --version
check_sdk "$python_bin"
"$python_bin" -B "$tool_dir/test_api.py"
