#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1

if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

root=$(cd "$(dirname "$0")" && pwd)
rosetta_home="${ROSETTA_HOME:-}"
bin_dir="$rosetta_home/main/source/bin"
db_dir="$rosetta_home/main/database"
py="${PYTHON_BIN:-python3}"

for bin in relax.static.linuxgccrelease cartesian_ddg.static.linuxgccrelease match.static.linuxgccrelease; do
    if [[ ! -x "$bin_dir/$bin" ]]; then
        echo "Missing Rosetta binary: $bin_dir/$bin" >&2
        exit 1
    fi
done
if [[ ! -d "$db_dir" ]]; then
    echo "Missing Rosetta database: $db_dir" >&2
    exit 1
fi

echo "Rosetta binaries and database found under $rosetta_home"
if [[ "${1:-}" != "--check" ]]; then
    "$py" -B "$root/test_api.py"
fi
echo "rosetta_ddg verified with $py"
