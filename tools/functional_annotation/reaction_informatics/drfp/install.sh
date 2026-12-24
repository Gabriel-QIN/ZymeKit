#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )) || [[ $# == 1 && $1 != --check && $1 != --check-pins ]]; then
    echo "Usage: ./install.sh [--check | --check-pins]" >&2
    exit 2
fi

python_bin=${PYTHON_BIN:-python}
prefix=${TOOL_PREFIX:-}
strict=false
if [[ ${1:-} == --check-pins ]]; then strict=true; fi
if [[ -v TOOL_PREFIX && -z "$prefix" ]]; then
    echo "TOOL_PREFIX must identify an environment." >&2
    exit 2
fi
if (( $# == 0 )); then
    prefix=${prefix:-"$HOME/.conda/envs/enzyme-drfp"}
    if [[ ! -x "$prefix/bin/python" ]]; then
        if [[ -e "$prefix" || -L "$prefix" ]]; then
            echo "No Python in the selected prefix. Choose an unused TOOL_PREFIX." >&2
            exit 1
        fi
        export https_proxy=${https_proxy:-${HTTPS_PROXY:-}}
        : "${https_proxy:?Set HTTPS_PROXY before downloading packages}"
        export http_proxy="$https_proxy" no_proxy='' NO_PROXY=''
        conda create -y -p "$prefix" -c conda-forge python=3.11 pip
        "$prefix/bin/python" -m pip install -r "$(dirname "$0")/requirements.txt"
        strict=true
    fi
fi
if [[ -n "$prefix" ]]; then
    python_bin="$prefix/bin/python"
fi
"$python_bin" -B - "$strict" <<'PY'
import sys
from importlib.metadata import version

from rdkit import rdBase
import numpy

if sys.version_info < (3, 10):
    raise SystemExit("Python 3.10 or newer is required.")
drfp = version("drfp")
print("DRFP", drfp, "NumPy", numpy.__version__, "RDKit", rdBase.rdkitVersion)
rdkit = tuple(int(part) for part in rdBase.rdkitVersion.split("."))
if (drfp, numpy.__version__, rdkit) != ("0.3.6", "1.26.4", (2022, 9, 5)):
    message = "Loaded versions differ from requirements.txt."
    if sys.argv[1] == "true":
        raise SystemExit(message)
    print(message, "Testing compatibility only.", file=sys.stderr)
PY
if $strict; then "$python_bin" -m pip check; fi
"$python_bin" -B "$(dirname "$0")/test_api.py"
