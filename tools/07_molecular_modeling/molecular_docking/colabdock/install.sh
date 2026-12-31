#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1

if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

root=$(cd "$(dirname "$0")" && pwd)
repo_dir="${COLABDOCK_REPO_DIR:-$root/upstream}"
params_dir="${COLABDOCK_PARAMS_DIR:-$root/data/params}"
py="${COLABDOCK_PYTHON:-$(command -v python3 || echo python3)}"

if [[ ! -f "$repo_dir/main.py" ]]; then
    echo "ColabDock main.py not found in $repo_dir" >&2
    exit 1
fi
if [[ ! -d "$params_dir" ]]; then
    echo "ColabDock params directory not found: $params_dir" >&2
    exit 1
fi
if [[ ! -x "$py" ]]; then
    echo "ColabDock Python not found: $py" >&2
    exit 1
fi

"$py" -B -c "import jax, numpy, ml_collections, joblib; print('ColabDock env OK, jax=' + jax.__version__)"
if [[ "${1:-}" != "--check" ]]; then
    "$py" -B "$root/test_api.py"
fi
echo "colabdock verified with $py"
