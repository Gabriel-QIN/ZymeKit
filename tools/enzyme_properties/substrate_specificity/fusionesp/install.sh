#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
if (( $# > 1 )); then
    echo "Usage: bash install.sh [--check | --check-source | --source]" >&2
    exit 2
fi
python_bin=${PYTHON_BIN:-python3}
if [[ "$python_bin" == */* && "$python_bin" != /* ]]; then
    python_bin="$PWD/$python_bin"
fi
prefix=${TOOL_PREFIX:-}
if [[ -n "$prefix" ]]; then
    [[ "$prefix" = /* ]] || prefix="$PWD/$prefix"
    python_bin="$prefix/bin/python"
fi
cd "$(dirname "$0")"
if [[ $# == 1 && $1 == --source ]]; then
    exec "$python_bin" -B source.py install
fi
if [[ $# == 1 && $1 == --check-source ]]; then
    exec "$python_bin" -B source.py check
fi
if (( $# == 0 )) && [[ -n "$prefix" && ! -x "$python_bin" ]]; then
    mkdir -p "$(dirname "$prefix")"
    exec 9>>"${prefix}.install.lock"
    flock 9
    if [[ ! -x "$python_bin" ]]; then
        if [[ -e "$prefix" || -L "$prefix" ]]; then
            echo "This prefix has no usable Python. Choose an unused TOOL_PREFIX." >&2
            exit 1
        fi
        conda create -y -p "$prefix" --override-channels -c conda-forge python=3.11 pip
        "$python_bin" -m pip install -r requirements.txt
    fi
fi
if (( $# == 1 )) && [[ $1 != --check ]]; then
    echo "Usage: bash install.sh [--check | --check-source | --source]" >&2
    exit 2
fi
"$python_bin" -I -c '
import ctypes, sys
from pathlib import Path
lib = Path(sys.executable).resolve().parent.parent / "lib" / "libstdc++.so.6"
if lib.is_file():
    try:
        ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)
    except OSError:
        pass
import torch, esm, transformers, safetensors
from rdkit import Chem
print(sys.version.split()[0], "torch", torch.__version__, "esm", esm.__version__, "transformers", transformers.__version__)
'
"$python_bin" -B - <<'PY'
import os
if os.environ.get("FUSIONESP_DATA"):
    from api import bundle
    bundle()
PY
"$python_bin" -B test_api.py
