#!/usr/bin/env bash
set -euo pipefail
export PYTHONNOUSERSITE=1

if (( $# > 1 )) || [[ $# == 1 && "$1" != --check ]]; then
    echo "Usage: ./install.sh [--check]" >&2
    exit 2
fi

repo_dir="${DIFFDOCK_REPO_DIR:-$root/upstream}"
score_dir="${DIFFDOCK_MODEL_DIR:-$repo_dir/workdir/v1.1/score_model}"
conf_dir="${DIFFDOCK_CONFIDENCE_MODEL_DIR:-$repo_dir/workdir/v1.1/confidence_model}"
py="${DIFFDOCK_PYTHON:-$(command -v python3 || echo python3)}"

if [[ ! -f "$repo_dir/inference.py" ]]; then
    echo "DiffDock inference.py not found in $repo_dir" >&2
    exit 1
fi
if [[ ! -d "$score_dir" || ! -d "$conf_dir" ]]; then
    echo "DiffDock v1.1 checkpoints missing under $score_dir / $conf_dir. Download diffdock_models.zip and set DIFFDOCK_MODEL_DIR and DIFFDOCK_CONFIDENCE_MODEL_DIR." >&2
    exit 1
fi
"$py" -B -c "import torch, torch_geometric, e3nn, rdkit; print('DiffDock env OK, torch=' + torch.__version__)"
echo "diffdock verified with $py"
