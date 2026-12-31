#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../.." && pwd)"
DEFAULT_BIN="${REPO_ROOT}/data/protein_engineering/mutation_effects/foldx/foldx"

resolve_bin() {
  if [[ -n "${FOLDX_BIN:-}" && -x "${FOLDX_BIN}" ]]; then
    echo "${FOLDX_BIN}"
    return 0
  fi
  if [[ -n "${FOLDX_DATA:-}" && -x "${FOLDX_DATA}/foldx" ]]; then
    echo "${FOLDX_DATA}/foldx"
    return 0
  fi
  if [[ -x "${HOME}/foldx/foldx" ]]; then
    echo "${HOME}/foldx/foldx"
    return 0
  fi
  if [[ -x "${DEFAULT_BIN}" ]]; then
    echo "${DEFAULT_BIN}"
    return 0
  fi
  return 1
}

if [[ "${1:-}" == "--check" ]]; then
  if BIN="$(resolve_bin)"; then
    echo "[OK] FoldX binary found: ${BIN}"
    exit 0
  else
    echo "[MISSING] FoldX binary not found."
    echo "Obtain an academic or commercial license at https://foldxsuite.crg.eu/,"
    echo "download the Linux binary, chmod +x it, and place it at ~/foldx/foldx"
    echo "(or set FOLDX_BIN / FOLDX_DATA)."
    exit 1
  fi
fi

if BIN="$(resolve_bin)"; then
  echo "[OK] FoldX is already installed at: ${BIN}"
  exit 0
fi

echo "FoldX is license-restricted and cannot be automatically downloaded."
echo "Please obtain a license from https://foldxsuite.crg.eu/ and place the"
echo "executable at ~/foldx/foldx (or set FOLDX_BIN / FOLDX_DATA)."
exit 1
