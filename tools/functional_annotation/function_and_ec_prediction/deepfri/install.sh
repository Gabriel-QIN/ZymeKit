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
    : "${DEEPFRI_DATA:?Set DEEPFRI_DATA to the model directory or PyTorch checkpoint}"
    exec "$py" -B example.py --reference-data "$DEEPFRI_DATA" --variant "${VARIANT:-sequence}" --ontology "${ONTOLOGY:-cc}" --device "${DEVICE:-cpu}" ;;
  --check-reference)
    : "${DEEPFRI_DATA:?Set DEEPFRI_DATA to the directory with the original weights and labels}"
    export PYTHONNOUSERSITE=1
    exec "$py" -B test_reference.py "$DEEPFRI_DATA" --device "${DEVICE:-cpu}" --ontology "${ONTOLOGY:-cc}" ;;
  --check)
    if [[ -n ${TOOL_PREFIX:-} ]]; then
        py="$TOOL_PREFIX/bin/python"
    fi ;;
  "")
    if [[ -n ${TOOL_PREFIX:-} ]] || ! "$py" -c 'import sys; sys.exit(sys.version_info < (3,10))'; then
        prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-deepfri-reader"}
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
