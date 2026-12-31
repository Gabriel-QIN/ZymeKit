#!/usr/bin/env bash
set -euo pipefail

ENV_PREFIX="${EVMUTATION_ENV_PREFIX:-$HOME/.zymekit/envs/evmutation}"
SRC_DIR="${ENV_PREFIX}/src/plmc"
BIN_DIR="${ENV_PREFIX}/bin"

mkdir -p "${ENV_PREFIX}/src" "${BIN_DIR}"

if [[ ! -d "${SRC_DIR}/.git" ]]; then
  git clone --depth 1 https://github.com/debbiemarkslab/plmc.git "${SRC_DIR}"
fi

make -C "${SRC_DIR}" all-openmp
cp "${SRC_DIR}/bin/plmc" "${BIN_DIR}/plmc"
chmod +x "${BIN_DIR}/plmc"

echo "Installed plmc binary to ${BIN_DIR}/plmc"
