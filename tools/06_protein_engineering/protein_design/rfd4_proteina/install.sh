#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--check" ]]; then
  bin="$(command -v rfd4-generate || true)"
  if [[ -z "${bin}" ]]; then
    echo "[MISSING] rfd4-generate executable not found on PATH."
    exit 1
  fi
  echo "[OK] rfd4-generate: ${bin}"
  ckpt_dir="${RFD4_PROTEINA_DATA:-${RFD4_PROTEINA_CKPT_DIR:-}}"
  if [[ -z "${ckpt_dir}" || ! -f "${ckpt_dir}/model.safetensors" ]]; then
    echo "[MISSING] RFD4_PROTEINA_DATA (config.json + model.safetensors) not configured."
    exit 1
  fi
  echo "[OK] RFD4 checkpoint: ${ckpt_dir}"
  exit 0
fi

echo "Install rfd4-proteina in a Python 3.12 CUDA environment (e.g. conda/pip) and set RFD4_PROTEINA_DATA to the checkpoint directory."
