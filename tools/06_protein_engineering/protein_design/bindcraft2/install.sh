#!/usr/bin/env bash
set -euo pipefail

# Standalone installer and environment checker for BindCraft2.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../.." && pwd)"
UPSTREAM_DIR="${BINDCRAFT2_HOME:-${REPO_ROOT}/data/protein_engineering/protein_design/bindcraft2/upstream}"
ENV_DIR="${BINDCRAFT2_ENV:-${REPO_ROOT}/data/protein_engineering/protein_design/bindcraft2/env}"
PROXY_URL="${HTTPS_PROXY:-${HTTP_PROXY:-http://127.0.0.1:7898}}"

CHECK_ONLY=0
if [[ "${1:-}" == "--check" ]]; then
  CHECK_ONLY=1
fi

check_env() {
  local ok=1
  echo "[bindcraft2] Upstream dir: ${UPSTREAM_DIR}"
  if [[ -f "${UPSTREAM_DIR}/pyproject.toml" ]]; then
    echo "[bindcraft2] Upstream repo: PRESENT"
  else
    echo "[bindcraft2] Upstream repo: MISSING"
    ok=0
  fi

  local bc_bin=""
  if [[ -x "${ENV_DIR}/bin/bindcraft" ]]; then
    bc_bin="${ENV_DIR}/bin/bindcraft"
  elif command -v bindcraft >/dev/null 2>&1; then
    bc_bin="$(command -v bindcraft)"
  elif [[ -x "${UPSTREAM_DIR}/.venv/bin/bindcraft" ]]; then
    bc_bin="${UPSTREAM_DIR}/.venv/bin/bindcraft"
  fi

  if [[ -n "${bc_bin}" ]]; then
    echo "[bindcraft2] CLI executable: ${bc_bin}"
  else
    echo "[bindcraft2] CLI executable: MISSING (not installed in PATH, ${ENV_DIR}, or ${UPSTREAM_DIR}/.venv)"
    ok=0
  fi

  local af2_dir="${UPSTREAM_DIR}/bindcraft/weights/alphafold"
  if [[ -d "${af2_dir}" ]] && compgen -G "${af2_dir}/*.npz" >/dev/null 2>&1; then
    echo "[bindcraft2] AlphaFold2 weights: PRESENT (${af2_dir})"
  else
    echo "[bindcraft2] AlphaFold2 weights: MISSING (5.3 GB downloaded on first run into ${af2_dir})"
  fi

  if [[ "${ok}" -eq 1 ]]; then
    echo "[bindcraft2] Status: READY"
    return 0
  else
    echo "[bindcraft2] Status: INCOMPLETE"
    return 1
  fi
}

if [[ "${CHECK_ONLY}" -eq 1 ]]; then
  check_env
  exit $?
fi

mkdir -p "$(dirname "${UPSTREAM_DIR}")"
if [[ ! -d "${UPSTREAM_DIR}/.git" ]]; then
  echo "[bindcraft2] Cloning PacesaLab/BindCraft2 into ${UPSTREAM_DIR}..."
  HTTPS_PROXY="${PROXY_URL}" HTTP_PROXY="${PROXY_URL}" \
    git clone --depth 1 https://github.com/PacesaLab/BindCraft2 "${UPSTREAM_DIR}"
fi

echo "[bindcraft2] Running upstream install.sh in ${UPSTREAM_DIR} (Python >= 3.12, GPU recommended)..."
cd "${UPSTREAM_DIR}"
HTTPS_PROXY="${PROXY_URL}" HTTP_PROXY="${PROXY_URL}" bash install.sh
echo "[bindcraft2] Done. Re-run with --check to verify."
