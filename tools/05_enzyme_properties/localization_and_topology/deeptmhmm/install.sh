#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
py="${PYTHON_BIN:-python}"
case "${1:-}" in
  --check) ;;
  "")
    if [[ -n "${TOOL_PREFIX:-}" ]]; then
        conda create -y -p "$TOOL_PREFIX" python=3.11 pip --no-default-packages
        py="$TOOL_PREFIX/bin/python"
    fi
    "$py" -m pip install -r requirements.txt
    "$py" -m pip check
    ;;
  *) echo "Usage: bash install.sh [--check]" >&2; exit 2 ;;
esac
"$py" - <<'PY'
import hashlib, sys
from pathlib import Path
from api import bundle
import torch, esm, numpy, Bio, h5py, PeptideBuilder, matplotlib, requests, tqdm
root = bundle()
sys.path.insert(0, str(root))
from experiments.tmhmm3.tm_models import TMHMM3
for line in Path("folds.sha256").read_text().splitlines():
    digest, filename = line.split()
    with (root / filename).open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise RuntimeError("Unexpected academic fold")
for item in ("args", "alphabet", "state_dict"):
    if not (root / f"esm_model_{item}.pt").stat().st_size:
        raise RuntimeError("Empty ESM asset")
print("DeepTMHMM academic 1.0, torch", torch.__version__)
PY
