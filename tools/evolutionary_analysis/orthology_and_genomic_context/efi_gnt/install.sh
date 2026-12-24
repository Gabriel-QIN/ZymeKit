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

prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-efi_gnt"}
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

root="$prefix/opt/evolution/EST"
files=(lib/EFI/GNT/GND/Schema.pm lib/EFI/GNT/GND/Reader.pm lib/EFI/Sequence/Type.pm)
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
            "https://codeload.github.com/EnzymeFunctionInitiative/EST/tar.gz/8d14bd156d53137e0ea8ca8a39a8f98791caefcf" -o "$archive"
    fi
    printf '%s  %s\n' '97aa93e3f1e7b8866c60fd46418d3fc71de61bf29f3df682eaf5608eef3f326c' "$archive" | sha256sum -c -
    for item in "${missing[@]}"; do
        tar -xOf "$archive" "EST-8d14bd156d53137e0ea8ca8a39a8f98791caefcf/$item" > "$tmp/file"
        mkdir -p "$(dirname "$root/$item")"
        cp -n "$tmp/file" "$root/$item"
    done
fi
"$prefix/bin/python" -B "$toolkit/test_api.py"
