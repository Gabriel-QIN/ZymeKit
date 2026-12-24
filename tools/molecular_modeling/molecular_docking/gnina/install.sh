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
prefix=${TOOL_PREFIX:-"$HOME/.local/gnina-1.3.3"}
if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
python_bin=${PYTHON_BIN:-python}
if [[ "$python_bin" == */* && "$python_bin" != /* ]]; then python_bin="$PWD/$python_bin"; fi

if [[ -n ${TOOL_PREFIX:-} ]] || ! command -v gnina >/dev/null; then
    target="$prefix/bin/gnina"
    if [[ ! -x "$target" || ! -f "$target" ]]; then
        if (( $# )) || [[ -e "$target" || -L "$target" ]]; then
            echo "The selected prefix has no usable gnina executable." >&2
            exit 1
        fi
        : "${GNINA_BINARY:?Set GNINA_BINARY to a trusted GNINA 1.3.3 Linux x86-64 release file}"
        expected=3340c1f49cd3c7c84d8699182a1c6af13c7fa2a22448d1204640446106f72172
        [[ "$(sha256sum -- "$GNINA_BINARY" | cut -d' ' -f1)" == "$expected" ]] || {
            echo "The selected binary differs from the tested release." >&2
            exit 1
        }
        mkdir -p "$prefix/bin"
        install -m 755 -- "$GNINA_BINARY" "$target"
    fi
    export PATH="$prefix/bin:$PATH"
fi
cd "$(dirname "$0")"
command -v gnina
gnina --version
"$python_bin" -B test_api.py
