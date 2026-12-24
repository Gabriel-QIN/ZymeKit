#!/usr/bin/env bash
set -euo pipefail
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: bash install.sh [--check]" >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX:-} && "$TOOL_PREFIX" != /* ]]; then
    TOOL_PREFIX="$PWD/$TOOL_PREFIX"
fi
cd "$(dirname "$0")"
python_bin=${PYTHON_BIN:-python}
if [[ -n ${TOOL_PREFIX:-} ]]; then
    python_bin="$TOOL_PREFIX/bin/python"
    if [[ ! -x "$python_bin" ]]; then
        echo "No Python executable in TOOL_PREFIX." >&2
        exit 1
    fi
fi
export ENZYMM_DATA=${ENZYMM_DATA:-"$PWD/data"}
if [[ $# == 0 ]]; then
    if [[ ! -f "$ENZYMM_DATA/enzymm-0.5.0.sif" ]]; then
        : "${ENZYMM_IMAGE:?Set ENZYMM_IMAGE to the trusted local EnzyMM 0.5.0 SIF}"
        test -s "$ENZYMM_IMAGE"
        mkdir -p "$ENZYMM_DATA"
        ln -s "$(realpath -- "$ENZYMM_IMAGE")" "$ENZYMM_DATA/enzymm-0.5.0.sif"
    fi
fi
singularity --version
"$python_bin" -B test_api.py
