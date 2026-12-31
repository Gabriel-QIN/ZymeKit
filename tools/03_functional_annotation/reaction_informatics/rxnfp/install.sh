#!/usr/bin/env bash
set -euo pipefail
if [[ -n ${TOOL_PREFIX:-} && "$TOOL_PREFIX" != /* ]]; then
    TOOL_PREFIX="$PWD/$TOOL_PREFIX"
fi
cd "$(dirname "$0")"
export PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
device=cpu
check=0
while (( $# )); do
    case "$1" in
        --check) check=1; shift ;;
        --device)
            [[ $# -gt 1 ]] || { echo 'Missing --device value' >&2; exit 2; }
            device="$2"
            shift 2
            ;;
        *) echo 'Usage: ./install.sh [--check] [--device cpu|cuda|auto]' >&2; exit 2 ;;
    esac
done
case "$device" in
    cpu) export CUDA_VISIBLE_DEVICES=""; build=cpu ;;
    cuda) build=cu121 ;;
    auto)
        if (( ! check )); then
            echo 'Choose cpu or cuda for a new install. Use --check --device auto for an existing interpreter.' >&2
            exit 2
        fi
        ;;
    *) echo 'Expected cpu, cuda or auto' >&2; exit 2 ;;
esac

python_bin=${PYTHON_BIN:-python}
if [[ -n ${TOOL_PREFIX:-} ]]; then
    python_bin="$TOOL_PREFIX/bin/python"
fi
if (( ! check )) && [[ -n ${TOOL_PREFIX:-} || -z ${PYTHON_BIN:-} ]]; then
    suffix=""
    if [[ "$device" == cuda ]]; then suffix="-cuda"; fi
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-rxnfp$suffix"}
    if [[ -z ${TOOL_PREFIX:-} ]] && "$python_bin" -B -c 'import rxnfp.transformer_fingerprints, torch, rdkit, sys
sys.exit(sys.argv[1] == "cuda" and torch.version.cuda is None)' "$device" >/dev/null 2>&1; then
        echo "Checking the active RXNFP environment."
    else
        python_bin="$prefix/bin/python"
        if [[ ! -x "$python_bin" ]]; then
            if [[ -e "$prefix" || -L "$prefix" ]]; then
                echo "No Python in the selected prefix. Choose an unused TOOL_PREFIX." >&2
                exit 1
            fi
            export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
            : "${https_proxy:?Set HTTPS_PROXY for Conda and pip downloads}"
            export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
            conda create -y -p "$prefix" --override-channels -c conda-forge python=3.8 pip=24.0
            "$python_bin" -m pip install "torch==2.2.2+$build" --extra-index-url "https://download.pytorch.org/whl/$build"
            "$python_bin" -m pip install -r requirements.txt
            "$python_bin" -m pip check
        fi
    fi
fi
"$python_bin" -B test_api.py --device "$device"
"$python_bin" -B -c 'import sys, torch
from rxnfp import __version__
print(f"RXNFP {__version__} tests passed for {sys.argv[1]} with PyTorch {torch.__version__}")' "$device"
