#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo 'Usage: ./install.sh [--check]' >&2
    exit 2
fi
toolkit=$(cd "$(dirname "$0")" && pwd)
if (( $# )); then
    python_bin=${PYTHON_BIN:-python}
    if [[ -n ${TOOL_PREFIX:-} ]]; then
        python_bin="$TOOL_PREFIX/bin/python"
    fi
    exec "$python_bin" -B "$toolkit/test_api.py"
fi

prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-consurf"}
[[ "$prefix" == /* ]] || prefix="$PWD/$prefix"
export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
export http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
if [[ ! -x "$prefix/bin/python" ]]; then
    if [[ -e "$prefix" || -L "$prefix" ]]; then
        echo 'Existing TOOL_PREFIX has no executable bin/python.' >&2
        exit 1
    fi
    : "${https_proxy:?Set HTTPS_PROXY before creating the Conda environment}"
    conda create -y -p "$prefix" -c conda-forge -c bioconda --file "$toolkit/requirements.txt"
fi

root="$prefix/opt/evolution/ConSurf"
files=(MSA_parser.py)
missing=()
for file in "${files[@]}"; do
    if [[ -f "$root/$file" && -s "$root/$file" ]]; then
        continue
    fi
    if [[ -e "$root/$file" || -L "$root/$file" ]]; then
        echo "Expected nonempty source file at $root/$file." >&2
        exit 1
    fi
    missing+=("$file")
done
if (( ${#missing[@]} )); then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    archive=${SOURCE_ARCHIVE:-"$tmp/source.tar.gz"}
    if [[ -z ${SOURCE_ARCHIVE:-} ]]; then
        : "${https_proxy:?Set HTTPS_PROXY for the source download}"
        curl --fail --location --max-time 120 --proxy "$https_proxy" \
            "https://codeload.github.com/leezx/ConSurf-StandAlone/tar.gz/56d5fb4bdb7fcee979dc75d08e74216bafc1e670" -o "$archive"
    fi
    printf '%s  %s\n' '234430cd5ca699e5b6060ebc3fd5cf22efd4836a0a83258f91724ad441b79b9f' "$archive" | sha256sum -c -
    for item in "${missing[@]}"; do
        tar -xOf "$archive" "ConSurf-StandAlone-56d5fb4bdb7fcee979dc75d08e74216bafc1e670/stand_alone_consurf-1.00/$item" > "$tmp/file"
        mkdir -p "$(dirname "$root/$item")"
        cp -n "$tmp/file" "$root/$item"
    done
fi
"$prefix/bin/python" -B "$toolkit/test_api.py"
