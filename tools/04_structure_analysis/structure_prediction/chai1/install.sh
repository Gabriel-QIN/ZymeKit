#!/usr/bin/env bash
set -euo pipefail

ENV_DIR="${CHAI1_ENV:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env}"
WEIGHTS_DIR="${CHAI_DOWNLOADS_DIR:-$ENV_DIR/weights}"

if [[ "${1:-}" == "--check" ]]; then
  BIN="${CHAI1_BIN:-$ENV_DIR/bin/chai-lab}"
  if [[ ! -x "$BIN" ]] && command -v chai-lab >/dev/null 2>&1; then
    BIN="$(command -v chai-lab)"
  fi
  if [[ -x "$BIN" && -f "$WEIGHTS_DIR/models_v2/trunk.pt" && -f "$WEIGHTS_DIR/conformers_v1.apkl" ]]; then
    echo "READY: $BIN (weights: $WEIGHTS_DIR)"
    exit 0
  else
    echo "MISSING: chai-lab binary or weights under $WEIGHTS_DIR" >&2
    exit 1
  fi
fi

CONDA_BIN="$(command -v mamba || command -v conda || true)"
if [[ -z "$CONDA_BIN" ]]; then
  echo "mamba or conda is required to create the Chai-1 environment." >&2
  exit 1
fi

if [[ ! -d "$ENV_DIR" ]]; then
  "$CONDA_BIN" create -y -p "$ENV_DIR" python=3.11 pip
fi
"$ENV_DIR/bin/pip" install --upgrade pip
"$ENV_DIR/bin/pip" install chai_lab
mkdir -p "$WEIGHTS_DIR"
echo "Installed Chai-1 environment at $ENV_DIR. Set CHAI_DOWNLOADS_DIR=$WEIGHTS_DIR."
