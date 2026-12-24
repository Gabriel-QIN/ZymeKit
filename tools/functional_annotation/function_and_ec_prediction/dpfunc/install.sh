#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )); then
    echo "Expected a single installation or verification mode." >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX:-} && "$TOOL_PREFIX" != /* ]]; then
    TOOL_PREFIX="$PWD/$TOOL_PREFIX"
fi
cd "$(dirname "$0")"
py=${PYTHON_BIN:-python3}
case "${1:-}" in
  --check-torch)
    : "${DPFUNC_DATA:?Set DPFUNC_DATA to the directory with the reference assets}"
    exec "$py" -B example.py --reference-data "$DPFUNC_DATA" --ontology "${ONTOLOGY:-cc}" --min-score 0.5 --device "${DEVICE:-cpu}" ;;
  --check-reference)
    : "${DPFUNC_DATA:?Set DPFUNC_DATA to the directory with the reference assets}"
    export PYTHONNOUSERSITE=1 DGLBACKEND=pytorch
    exec "$py" -B test_reference.py "$DPFUNC_DATA" --ontology "${ONTOLOGY:-cc}" --device "${DEVICE:-cpu}" ;;
  --check)
    if [[ -n ${TOOL_PREFIX:-} ]]; then
        py="$TOOL_PREFIX/bin/python"
    fi ;;
  "")
    if [[ -n ${TOOL_PREFIX:-} ]] || ! "$py" -c 'import sys; sys.exit(sys.version_info < (3,10))'; then
        prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-dpfunc-reader"}
        if [[ ! -x "$prefix/bin/python" ]]; then
            if [[ -e "$prefix" ]]; then
                echo "No Python executable in $prefix. Select an unused TOOL_PREFIX." >&2
                exit 1
            fi
            export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
            : "${https_proxy:?Configure HTTPS_PROXY before downloading}"
            export http_proxy="$https_proxy" no_proxy='' NO_PROXY=''
            conda create -y -p "$prefix" -c conda-forge python=3.13 pip
        fi
        py="$prefix/bin/python"
    fi ;;
  *) echo "Usage: ./install.sh [--check | --check-torch | --check-reference]" >&2; exit 2 ;;
esac
"$py" -I -c 'import sys; print(sys.version); sys.exit(sys.version_info < (3,10))'
"$py" -B test_api.py
