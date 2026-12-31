#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1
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
if (( $# > 1 )) || [[ $# == 1 && $1 != --check ]]; then
    echo "Usage: bash install.sh [--check | --check-source | --source]" >&2
    exit 2
fi

env_root="$(dirname "$(dirname "$python_bin")")"
if [[ -d "$env_root/lib" ]]; then
    export LD_LIBRARY_PATH="$env_root/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

"$python_bin" -I -S -c 'import sys; sys.exit("Python 3.10+ required") if sys.version_info < (3,10) else print(sys.version.split()[0])'
"$python_bin" -B -c 'import numpy, torch, sklearn, transformers; print("imports ok:", torch.__version__, sklearn.__version__, transformers.__version__)'
"$python_bin" -B test_api.py
