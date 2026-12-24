#!/usr/bin/env bash
set -euo pipefail
mode=${1:-}
case "$mode" in
    ""|--check) ;;
    *) echo 'Usage: ./install.sh [--check]' >&2; exit 2 ;;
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
if [[ -z "$mode" ]]; then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-maximal_marginal_relevance"}
    deps=requirements.txt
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
            conda create -y -p "$prefix" -c conda-forge -c bioconda python=3.13 pip
        fi
        export PATH="$prefix/bin:$PATH"
        "$python_bin" -m pip install -r "$deps"
    fi
fi
"$python_bin" -B test_api.py
