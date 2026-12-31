#!/usr/bin/env bash
set -euo pipefail
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: bash install.sh [--check]" >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX+x} && -z "$TOOL_PREFIX" ]]; then
    echo "TOOL_PREFIX must identify a binary installation." >&2
    exit 2
fi
prefix=${TOOL_PREFIX:-"$HOME/.local/vina-split"}
if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
python_bin=${PYTHON_BIN:-python}
if [[ "$python_bin" == */* && "$python_bin" != /* ]]; then python_bin="$PWD/$python_bin"; fi

if [[ -n ${TOOL_PREFIX:-} ]] || ! command -v vina_split >/dev/null; then
    target="$prefix/bin/vina_split"
    if [[ ! -x "$target" || ! -f "$target" ]]; then
        if (( $# )) || [[ -e "$target" || -L "$target" ]]; then
            echo "The selected prefix has no usable vina_split executable." >&2
            exit 1
        fi
        : "${VINA_SPLIT_BINARY:?Provide a trusted vina_split binary from the AutoDock Vina release}"
        mkdir -p "$prefix/bin"
        install -m 755 -- "$VINA_SPLIT_BINARY" "$target"
    fi
    export PATH="$prefix/bin:$PATH"
fi
cd "$(dirname "$0")"
command -v vina_split
vina_split --version
"$python_bin" -B test_api.py
