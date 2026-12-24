#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
export PYTHONNOUSERSITE=1
python_bin=${PYTHON_BIN:-python3}
if [[ $# == 1 && $1 == --source ]]; then
    exec "$python_bin" -B "$root/source.py" install
fi
if [[ $# == 1 && $1 == --check-source ]]; then
    exec "$python_bin" -B "$root/source.py" check
fi
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: bash install.sh [--check]" >&2
    exit 2
fi
if [[ -v TOOL_PREFIX && -z ${TOOL_PREFIX:-} ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX:-} ]] || (( $# == 0 )); then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-pesto"}
    if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
    python_bin="$prefix/bin/python"
    if (( $# == 0 )) && [[ ! -e "$prefix" && ! -L "$prefix" ]]; then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY for package downloads}"
        export https_proxy http_proxy="$https_proxy"
        conda create -y -p "$prefix" -c conda-forge python=3.11 pip
        "$python_bin" -m pip install -r "$root/requirements.txt"
    fi
    if [[ ! -f "$python_bin" || ! -x "$python_bin" ]]; then
        echo "Missing Python in selected prefix: $python_bin" >&2
        exit 1
    fi
    export PATH="$prefix/bin:$PATH"
fi
"$python_bin" -B -c 'import sys; sys.exit("Python 3.10+ required") if sys.version_info < (3,10) else print(sys.version.split()[0])'
"$python_bin" -B "$root/test_api.py"
