#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo 'Usage: ./install.sh [--check]' >&2
    exit 2
fi
toolkit=$(cd "$(dirname "$0")" && pwd)
python_bin=${PYTHON_BIN:-python3}
prefix=${TOOL_PREFIX:-"$HOME/.local/opt/rate4site-3.0.0"}
[[ "$prefix" == /* ]] || prefix="$PWD/$prefix"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
if [[ -n ${TOOL_PREFIX:-} || -n ${RATE4SITE_PACKAGE:-} ]] || ! command -v rate4site >/dev/null; then
    if [[ -x "$prefix/bin/rate4site" ]]; then
        export PATH="$prefix/bin:$PATH"
    elif [[ -x "$prefix/usr/bin/rate4site" ]]; then
        export PATH="$prefix/usr/bin:$PATH"
    else
        if (( $# )) || [[ -e "$prefix" || -L "$prefix" ]]; then
            echo 'Expected rate4site in bin or usr/bin under TOOL_PREFIX, or an unused installation path.' >&2
            exit 1
        fi
        [[ $(uname -m) == x86_64 && $(uname -s) == Linux ]]
        if [[ -n ${RATE4SITE_PACKAGE:-} ]]; then
            # Verify both payload files in scratch space before creating the prefix.
            install -m755 -- "$RATE4SITE_PACKAGE/usr/bin/rate4site" "$tmp/rate4site"
            install -m644 -- "$RATE4SITE_PACKAGE/usr/share/doc/rate4site/copyright" "$tmp/copyright"
            (
                cd "$tmp"
                sha256sum --check <<'DIGESTS'
b520ecedf77d0279698f2835c30e4594e45f8e00b932a0edc89c16ce1e037a68  rate4site
a083ed6a71e193df9e41af5c2724b582805f8da1de5aff90d0625c3fb4b6f527  copyright
DIGESTS
            )
            install -Dm755 -- "$tmp/rate4site" "$prefix/usr/bin/rate4site"
            install -Dm644 -- "$tmp/copyright" "$prefix/usr/share/doc/rate4site/copyright"
        else
            : "${https_proxy:=${HTTPS_PROXY:-}}"
            : "${https_proxy:?Set HTTPS_PROXY before installing}"
            export https_proxy http_proxy="$https_proxy" NO_PROXY='' no_proxy=''
            curl --fail --location --output "$tmp/rate4site.deb" https://archive.ubuntu.com/ubuntu/pool/universe/r/rate4site/rate4site_3.0.0-8_amd64.deb
            printf '98f7df0043efac771c7e7145f1be503f91da386d60d130a5ba811145ab744f84  %s\n' "$tmp/rate4site.deb" | sha256sum -c -
            dpkg-deb -x "$tmp/rate4site.deb" "$prefix"
        fi
        export PATH="$prefix/usr/bin:$PATH"
    fi
fi
version=$(cd "$tmp" && rate4site -h </dev/null 2>&1)
banner=${version%%$'\n'*}
printf '%s\n' "$banner"
[[ "$banner" == 'rate4site version 3.0.0.' ]] || { echo 'Expected Rate4Site 3.0.0.' >&2; exit 1; }
"$python_bin" -B "$toolkit/test_api.py"
