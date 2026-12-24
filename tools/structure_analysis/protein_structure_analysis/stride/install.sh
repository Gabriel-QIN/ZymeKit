#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
if [[ -v TOOL_PREFIX && -z ${TOOL_PREFIX:-} ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
root=$(cd "$(dirname "$0")" && pwd)
python_bin=${PYTHON_BIN:-python}
# The Bioconda package named stride is an unrelated read assembler.
# Protein STRIDE allows academic use. Commercial use requires written permission.
revision=867a5eb0f2479cb16615512a53ee472c54649505
if [[ -n ${TOOL_PREFIX:-} ]] || (( $# == 0 )); then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-stride"}
    if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
    python_bin="$prefix/bin/python"
    if (( $# == 0 )) && [[ ! -e "$prefix" ]]; then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY before installing}"
        export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
        conda create -y -p "$prefix" -c conda-forge python=3.13
        tmp=$(mktemp -d)
        trap 'rm -rf -- "$tmp"' EXIT
        git init -q "$tmp"
        git -C "$tmp" fetch --depth 1 https://github.com/MDAnalysis/stride.git "$revision"
        git -C "$tmp" checkout -q --detach FETCH_HEAD
        make -C "$tmp/src"
        install -Dm644 "$tmp/LICENSE" "$prefix/share/stride/LICENSE"
        install -m755 "$tmp/src/stride" "$prefix/bin/stride"
        printf '%s\n' "$revision" > "$prefix/share/stride/revision"
    fi
    for exe in python stride; do
        if [[ ! -x "$prefix/bin/$exe" || ! -f "$prefix/bin/$exe" ]]; then
            echo "Missing executable in selected prefix: $prefix/bin/$exe" >&2
            exit 1
        fi
    done
    export PATH="$prefix/bin:$PATH"
fi
exe=$(command -v stride)
usage=$("$exe" -h 2>&1 || true)
grep -F 'secondary structure assignment' <<< "$usage" || {
    echo 'Expected protein STRIDE. Select an empty TOOL_PREFIX for a new install.' >&2
    exit 1
}
record="$(dirname "$exe")/../share/stride/revision"
if [[ -r "$record" ]]; then cat "$record"; else sha256sum "$exe"; fi
"$python_bin" -B "$root/test_api.py"
