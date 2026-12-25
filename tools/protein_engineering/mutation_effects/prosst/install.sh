#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--check" ]]; then
  if [[ -z "${PROSST_DATA:-}" ]]; then
    echo "[MISSING] PROSST_DATA is not set (should point to AI4Protein--ProSST-20 weights)."
    exit 1
  fi
  if [[ ! -f "${PROSST_DATA}/config.json" || ! -f "${PROSST_DATA}/model.safetensors" ]]; then
    echo "[MISSING] PROSST_DATA=${PROSST_DATA} is missing config.json or model.safetensors."
    exit 1
  fi
  python3 -c "import torch, transformers, prosst.structure.get_sst_seq" >/dev/null 2>&1 || {
    echo "[MISSING] Required Python packages (torch, transformers, prosst) are not available."
    exit 1
  }
  echo "[OK] ProSST environment and model weights verified at ${PROSST_DATA}"
  exit 0
fi

export HTTPS_PROXY="${HTTPS_PROXY:-http://127.0.0.1:7898}"
export HTTP_PROXY="${HTTP_PROXY:-http://127.0.0.1:7898}"
python3 -m pip install -r "$(dirname "$0")/requirements.txt"
