#!/usr/bin/env bash
set -euo pipefail

ENV_PREFIX="${OSTIR_ENV_PREFIX:-$HOME/.zymekit/envs/ostir}"
MAMBA_BIN="${MAMBA_BIN:-$(command -v mamba || command -v conda || echo mamba)}"

"${MAMBA_BIN}" create -y -p "${ENV_PREFIX}" -c conda-forge -c bioconda \
  python=3.11 ostir viennarna pytest

echo "Installed OSTIR + ViennaRNA into ${ENV_PREFIX}"
