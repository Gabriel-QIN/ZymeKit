#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../.." && pwd)"
UPSTREAM_DIR="${BOLTZGEN_UPSTREAM_DIR:-${REPO_ROOT}/data/protein_engineering/protein_design/boltzgen/upstream}"
ENV_NAME="${BOLTZGEN_CONDA_ENV:-boltzgen}"
PYTHON_BIN="${BOLTZGEN_PYTHON:-$(command -v python3 || true)}"
PROXY_URL="${HTTPS_PROXY:-http://127.0.0.1:7898}"

check_only=false
if [[ "${1:-}" == "--check" ]]; then
    check_only=true
fi

echo "BoltzGen toolkit check:"
echo "  upstream_dir: ${UPSTREAM_DIR}"
echo "  python_bin:   ${PYTHON_BIN:-missing}"
echo "  conda_env:    ${ENV_NAME}"

if [[ -d "${UPSTREAM_DIR}/.git" ]]; then
    echo "  upstream_git: present"
else
    echo "  upstream_git: missing (clone https://github.com/HannesStark/boltzgen)"
fi

if command -v boltzgen >/dev/null 2>&1; then
    echo "  boltzgen_cli: $(command -v boltzgen)"
else
    echo "  boltzgen_cli: missing"
fi

if [[ -n "${PYTHON_BIN}" ]] && "${PYTHON_BIN}" -c "import boltzgen" >/dev/null 2>&1; then
    echo "  python_pkg:   installed"
    exit 0
fi

echo "  python_pkg:   missing"
if [[ "${check_only}" == true ]]; then
    exit 1
fi

if ! command -v conda >/dev/null 2>&1; then
    echo "ERROR: conda is required to create the '${ENV_NAME}' environment." >&2
    exit 1
fi

echo "Creating/updating Conda environment '${ENV_NAME}' (Python 3.12)..."
conda create -n "${ENV_NAME}" python=3.12 -y || true
CONDA_PY="$(conda run -n "${ENV_NAME}" which python)"

if [[ -d "${UPSTREAM_DIR}" ]]; then
    HTTPS_PROXY="${PROXY_URL}" HTTP_PROXY="${PROXY_URL}" "${CONDA_PY}" -m pip install -e "${UPSTREAM_DIR}"
else
    HTTPS_PROXY="${PROXY_URL}" HTTP_PROXY="${PROXY_URL}" "${CONDA_PY}" -m pip install boltzgen
fi

echo "BoltzGen installation finished. Verify with: ${CONDA_PY} -m boltzgen.cli.boltzgen --help"
