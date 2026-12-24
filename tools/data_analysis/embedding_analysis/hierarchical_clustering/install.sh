#!/usr/bin/env bash
set -euo pipefail
mode=${1:-}
case "$mode" in
    ""|--cuda|--check|--check-cuda) ;;
    *) echo 'Usage: ./install.sh [--cuda | --check | --check-cuda]' >&2; exit 2 ;;
esac
if (( $# > 1 )) || [[ $# == 1 && -z "$mode" ]]; then
    echo 'Choose one option, or omit it for CPU installation.' >&2
    exit 2
fi
if [[ -v TOOL_PREFIX ]]; then
    : "${TOOL_PREFIX:?TOOL_PREFIX must be a nonempty path}"
    [[ "$TOOL_PREFIX" == /* ]] || TOOL_PREFIX="$PWD/$TOOL_PREFIX"
    python_bin="$TOOL_PREFIX/bin/python"
    if [[ "$mode" == --check* && ! -x "$python_bin" ]]; then
        echo "Missing Python executable at $python_bin" >&2
        exit 2
    fi
else
    python_bin=${PYTHON_BIN:-python}
fi
if [[ "$python_bin" == */* && "$python_bin" != /* ]]; then python_bin="$PWD/$python_bin"; fi
export PYTHONNOUSERSITE=1
cd "$(dirname "$0")"
if [[ -z "$mode" || "$mode" == --cuda ]]; then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-hierarchical_clustering"}
    deps=requirements.txt
    py=3.13
    if [[ "$mode" == --cuda ]]; then
        deps=requirements-cuda.txt
        py=3.11
        prefix=${TOOL_PREFIX:-"$prefix-cuda"}
    fi
    python_bin="$prefix/bin/python"
    # All requirements files use exact distribution pins.
    if [[ ! -x "$python_bin" ]] || ! "$python_bin" -B - "$deps" <<'PYTHON'
import sys
from importlib.metadata import PackageNotFoundError, version

try:
    with open(sys.argv[1]) as requirements:
        for line in requirements:
            if not line.strip() or line.startswith("#"):
                continue
            name, pin = line.strip().split("==")
            if version(name) != pin:
                sys.exit(1)
except PackageNotFoundError:
    sys.exit(1)
PYTHON
    then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before installing}"
        export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        if [[ ! -x "$python_bin" ]]; then
            conda create -y -p "$prefix" --override-channels -c conda-forge "python=$py" pip
        fi
        export PATH="$prefix/bin:$PATH"
        "$python_bin" -m pip install -r "$deps"
    fi
    "$python_bin" -m pip check
fi
CUDA_VISIBLE_DEVICES="" "$python_bin" -B test_api.py
if [[ "$mode" == --cuda || "$mode" == --check-cuda ]]; then
    "$python_bin" -B -c 'from test_api import check, run, request, test_devices
result = run(**request, device="cuda")
assert result["device"] == "cuda"
check(result)
test_devices()
print("CUDA example and device tests passed.")'
fi
