#!/usr/bin/env bash
set -euo pipefail

GRAPHBIND_ENV="${GRAPHBIND_ENV:-$HOME/.zymekit/envs/graphbind}"
GRAPHBIND_ROOT="${GRAPHBIND_ROOT:-$(cd "$(dirname "$0")" && pwd)/upstream}"
PYTHON_BIN="${PYTHON_BIN:-$GRAPHBIND_ENV/bin/python}"

if [[ "${1:-}" == "--check" ]]; then
  if [[ ! -x "$PYTHON_BIN" ]]; then
    echo "ERROR: GraphBind python not found at $PYTHON_BIN" >&2
    exit 1
  fi
  if [[ ! -d "$GRAPHBIND_ROOT/models" ]]; then
    echo "ERROR: GraphBind models directory not found at $GRAPHBIND_ROOT/models" >&2
    exit 1
  fi
  "$PYTHON_BIN" -c "import torch, torch_geometric, numpy, pandas, Bio; print('GraphBind environment OK:', torch.__version__, torch_geometric.__version__)"
  for m in PDNA PRNA PCA PMG PMN PATP PHEM; do
    test -f "$GRAPHBIND_ROOT/models/$m/model/model0.pth" || { echo "MISSING: $m/model/model0.pth" >&2; exit 1; }
  done
  echo "All 7 GraphBind model checkpoints present under $GRAPHBIND_ROOT/models"
  exit 0
fi

echo "GraphBind reuses the existing local environment at $GRAPHBIND_ENV and models at $GRAPHBIND_ROOT."
echo "Run 'bash install.sh --check' to verify the runtime and all seven model checkpoints."
