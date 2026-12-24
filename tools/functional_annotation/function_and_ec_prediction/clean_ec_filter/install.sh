#!/usr/bin/env bash
set -euo pipefail
if (( $# > 1 )) || [[ ${1:---check} != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi
py=${PYTHON_BIN:-python3}
if [[ -n ${TOOL_PREFIX:-} ]]; then
    py="$TOOL_PREFIX/bin/python"
fi
"$py" -I -c 'import sys; print(sys.version); sys.exit(sys.version_info < (3, 10))'
PYTHONNOUSERSITE=1 "$py" -B "$(dirname "$0")/test_api.py"
