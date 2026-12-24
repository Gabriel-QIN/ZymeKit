#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
export PYTHONNOUSERSITE=1
python_bin=${PYTHON_BIN:-python}
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: bash install.sh [--check]" >&2
    exit 2
fi
if [[ -v TOOL_PREFIX && -z ${TOOL_PREFIX:-} ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
if [[ -n ${TOOL_PREFIX:-} ]] || { (( $# == 0 )) && ! command -v java >/dev/null; }; then
    prefix=${TOOL_PREFIX:-"$HOME/.conda/envs/enzyme-caver"}
    if [[ "$prefix" != /* ]]; then prefix="$PWD/$prefix"; fi
    python_bin="$prefix/bin/python"
    if (( $# == 0 )) && [[ ! -e "$prefix" && ! -L "$prefix" ]]; then
        : "${https_proxy:=${HTTPS_PROXY:-}}"
        : "${https_proxy:?Set HTTPS_PROXY for package downloads}"
        export https_proxy http_proxy="$https_proxy"
        conda create -y -p "$prefix" -c conda-forge python=3.11 openjdk=8
    fi
    if [[ ! -f "$python_bin" || ! -x "$python_bin" ]]; then
        echo "Missing Python in selected prefix: $python_bin" >&2
        exit 1
    fi
    if [[ ! -f "$prefix/bin/java" || ! -x "$prefix/bin/java" ]]; then
        echo "Missing java in selected prefix: $prefix" >&2
        exit 1
    fi
    export PATH="$prefix/bin:$PATH"
fi
export CAVER_DATA=${CAVER_DATA:-"$root/data"}
if (( $# == 0 )) && [[ ! -f "$CAVER_DATA/caver.jar" ]]; then
    : "${CAVER_ARCHIVE:?Provide the official CAVER 3.0.3 zip in CAVER_ARCHIVE}"
    "$python_bin" -B - <<'PY'
from hashlib import sha256
import os
from pathlib import Path
from zipfile import ZipFile

archive = Path(os.environ["CAVER_ARCHIVE"])
digest = "de9c4372d714c95bb135b4a9b65bd8399ec7e0c2148906a4304a13bc06b2f14a"
if sha256(archive.read_bytes()).hexdigest() != digest:
    raise SystemExit("Wrong CAVER archive digest")
dest = Path(os.environ["CAVER_DATA"]).resolve()
if dest.exists():
    raise SystemExit("Use a new CAVER_DATA directory for extraction")
with ZipFile(archive) as bundle:
    roots = [Path(n).parent for n in bundle.namelist() if Path(n).name == "caver.jar"]
    if len(roots) != 1:
        raise SystemExit("Missing or ambiguous caver.jar")
    for entry in bundle.infolist():
        path = Path(entry.filename)
        if entry.is_dir() or not path.is_relative_to(roots[0]):
            continue
        output = (dest / path.relative_to(roots[0])).resolve()
        if not output.is_relative_to(dest):
            raise SystemExit("Invalid archive path")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("xb") as handle:
            handle.write(bundle.read(entry))
PY
fi
java -version
test -s "$CAVER_DATA/caver.jar"
test -d "$CAVER_DATA/lib"
sha256sum -- "$CAVER_DATA/caver.jar"
"$python_bin" -B "$root/test_api.py"
