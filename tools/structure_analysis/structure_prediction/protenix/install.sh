#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1

if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

repo_dir="${PROTENIX_REPO_DIR:-$root/upstream}"
ckpt="${PROTENIX_CHECKPOINT:-}"
py="${PROTENIX_PYTHON:-python3}"

if [[ ! -f "$repo_dir/runner/inference.py" ]]; then
    echo "Protenix runner/inference.py not found in $repo_dir" >&2
    exit 1
fi
if [[ -z "$ckpt" || ! -f "$ckpt" ]]; then
    echo "Protenix checkpoint missing. Download model_v1.pt and set PROTENIX_CHECKPOINT." >&2
    exit 1
fi
"$py" -B -c "import torch, protenix; print('Protenix env OK, torch=' + torch.__version__)"
echo "protenix verified with $py"
