#!/usr/bin/env bash
set -euo pipefail

ENV_PREFIX="${IUPRED3_ENV_PREFIX:-$HOME/.zymekit/envs/iupred3}"
MAMBA_BIN="${MAMBA_BIN:-$(command -v mamba || command -v conda || echo mamba)}"

"${MAMBA_BIN}" create -y -p "${ENV_PREFIX}" -c conda-forge \
  python=3.11 pip pytest numpy scipy

TORCH_INDEX_URL="${TORCH_INDEX_URL:-https://download.pytorch.org/whl/cpu}"
"${ENV_PREFIX}/bin/pip" install torch --index-url "${TORCH_INDEX_URL}"
"${ENV_PREFIX}/bin/pip" install git+https://github.com/doszilab/AIUPred.git

echo "Installed open-source AIUPred (Dosztanyi lab, successor to registration-gated IUPred3) into ${ENV_PREFIX}"
