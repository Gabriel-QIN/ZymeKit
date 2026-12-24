#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
here=$(cd "$(dirname "$0")" && pwd)
if (( $# == 1 )) && [[ $1 == --check ]]; then
    if [[ -n ${TOOL_PREFIX:-} ]]; then
        exec "$TOOL_PREFIX/bin/python" -B "$here/test_api.py"
    fi
    exec "${PYTHON_BIN:-python}" -B "$here/test_api.py"
fi
if (( $# )) && [[ $# != 2 || $1 != --offline-wheels || ! -d ${2:-} ]]; then
    echo "Usage: ./install.sh [--check | --offline-wheels DIRECTORY]" >&2
    exit 2
fi
prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-fastatojson"}
if (( $# )); then
    # Read the same version pins used by the default Conda installation.
    python_spec=$(grep '^python=' "$here/requirements.txt")
    bio_spec=$(grep '^biopython=' "$here/requirements.txt")
    if [[ ! -x "$prefix/bin/python" ]]; then
        conda create --offline -y -p "$prefix" -c conda-forge "$python_spec" pip
    fi
    PIP_CONFIG_FILE=/dev/null "$prefix/bin/python" -m pip --isolated --disable-pip-version-check install \
        --no-index --only-binary=:all: --find-links "$(cd "$2" && pwd)" "${bio_spec/=/==}"
elif [[ ! -x "$prefix/bin/python" ]]; then
    export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
    : "${https_proxy:?Set HTTPS_PROXY before creating the Conda environment}"
    export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
    conda create -y -p "$prefix" -c conda-forge --file "$here/requirements.txt"
fi
"$prefix/bin/python" -B "$here/test_api.py"
