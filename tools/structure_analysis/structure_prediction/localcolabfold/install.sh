#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1

if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

root=$(cd "$(dirname "$0")" && pwd)
bin_dir="${LOCALCOLABFOLD_BIN:-$(dirname "$(command -v colabfold_batch 2>/dev/null || echo /usr/bin/colabfold_batch)")}"
data_dir="${LOCALCOLABFOLD_DATA_DIR:-$root/data}"
db_dir="${LOCALCOLABFOLD_DB_DIR:-$root/db}"
py="${PYTHON_BIN:-$bin_dir/python}"

if [[ ! -x "$bin_dir/colabfold_batch" ]]; then
    echo "colabfold_batch not found in $bin_dir. Set LOCALCOLABFOLD_BIN or install via localcolabfold/install_colabbatch_linux.sh." >&2
    exit 1
fi
if [[ ! -d "$data_dir/params" ]]; then
    echo "ColabFold params directory not found: $data_dir/params" >&2
    exit 1
fi

"$py" -B -c "import colabfold, jax; print('LocalColabFold env OK, jax=' + jax.__version__)"
if [[ -d "$db_dir" && -f "$db_dir/uniref30_2302_db" ]]; then
    echo "Local MMseqs2 database found: $db_dir"
fi
if [[ "${1:-}" != "--check" ]]; then
    "$py" -B "$root/test_api.py"
fi
echo "localcolabfold verified with $py"
