#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
root=$(cd "$(dirname "$0")" && pwd)
if [[ -n ${DALI_ROOT:-} ]] || ! command -v dali.pl >/dev/null; then
    prefix=${DALI_ROOT:-"$HOME/.local/opt/DaliLite.v5"}
    if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
    if [[ ${1:-} != --check && ! -x "$prefix/bin/serialcompare" ]]; then
        if [[ ! -d "$prefix" ]]; then
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before downloading DaliLite}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
            git init -q "$prefix"
            git -C "$prefix" fetch --depth 1 https://github.com/liisaholm/DaliLite.v5.git 152dc04c257019d1714bf198592a69853c3f4681
            git -C "$prefix" checkout -q --detach FETCH_HEAD
        fi
        make -C "$prefix/bin"
    fi
    if [[ ${1:-} != --check && ! -e "$prefix/bin/dali.conf" ]]; then
        cp "$prefix/bin/dali.conf.example" "$prefix/bin/dali.conf"
    fi
    if [[ ! -x "$prefix/bin/dali.pl" ]]; then
        echo "Missing dali.pl in selected DALI_ROOT." >&2
        exit 1
    fi
    export PATH="$prefix/bin:$PATH"
fi
folder=$(dirname "$(realpath "$(command -v dali.pl)")")
grep -m1 -F 'DaliLite.v5' "$folder/dali.pl"
for bin in serialcompare dsspcmbi fssp; do
    test -x "$folder/$bin"
done
"${PYTHON_BIN:-python3}" -B "$root/test_api.py"
