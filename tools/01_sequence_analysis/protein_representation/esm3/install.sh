#!/usr/bin/env bash
set -euo pipefail
prefix=${TOOL_PREFIX:-}
if [[ -n $prefix && $prefix != /* ]]; then prefix="$PWD/$prefix"; fi
cd "$(dirname "$0")"
export PYTHONNOUSERSITE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}" MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
python_bin=${PYTHON_BIN:-python}
if [[ -n $prefix ]]; then
    python_bin="$prefix/bin/python"
    if (( $# )) && [[ ! -x "$python_bin" ]]; then
        echo "Missing Python in the selected environment" >&2
        exit 1
    fi
fi
if (( $# > 1 )); then
    echo "Usage: bash install.sh [--check | --check-sdk | --check-model]" >&2
    exit 2
fi
case "${1:-}" in
  --check-sdk)
    "$python_bin" -B -c 'import esm; from test_api import test_preflight; test_preflight(); print("ESM3 SDK", esm.__version__, "tokenizer verified. Model not executed.")'
    exit 0
    ;;
  --check|--check-model) ;;
  "")
    prefix=${prefix:-"$HOME/.conda/envs/enzyme-esm3"}
    python_bin="$prefix/bin/python"
    # Compare the pinned public versions without importing model libraries.
    if [[ ! -x "$python_bin" ]] || ! "$python_bin" -B - <<'PYTHON'
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

try:
    for line in Path("requirements.txt").read_text().splitlines():
        pin = line.partition("#")[0].strip()
        if pin:
            name, expected = pin.split("==")
            if version(name).partition("+")[0] != expected:
                raise SystemExit(1)
except PackageNotFoundError:
    raise SystemExit(1)
PYTHON
    then
        if [[ ${CONDA_OFFLINE:-false} == true ]]; then
            export PIP_NO_INDEX=1
        else
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading packages}"
            export https_proxy http_proxy="$https_proxy"
        fi
        if [[ ! -x "$python_bin" ]]; then
            conda create -y -p "$prefix" -c conda-forge python=3.12 pip
        fi
        "$python_bin" -m pip install -r requirements.txt
    fi
    ;;
  *) echo "Usage: bash install.sh [--check | --check-sdk | --check-model]" >&2; exit 2 ;;
esac
"$python_bin" -B -c 'import esm, torch; print("esm", esm.__version__, "torch", torch.__version__)'
if [[ ${1:-} == --check-model || -n ${ESM3_DATA:-} || -f checkpoint/data/weights/esm3_sm_open_v1.pth ]]; then
    exec "$python_bin" -B test_api.py
fi
"$python_bin" -B -c 'from test_api import test_preflight; test_preflight(); print("SDK and literal comparisons verified. Model not executed. Use --check-model for a required checkpoint.")'
