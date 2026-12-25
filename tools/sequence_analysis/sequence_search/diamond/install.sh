#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == "--check" ]]; then
  if command -v diamond >/dev/null 2>&1; then
    echo "[OK] diamond executable found: $(command -v diamond) ($(diamond version 2>&1 | head -n1))"
    exit 0
  fi
  echo "[MISSING] diamond executable not found. Install via: conda install -c bioconda diamond"
  exit 1
fi

export HTTPS_PROXY="${HTTPS_PROXY:-http://127.0.0.1:7898}"
export HTTP_PROXY="${HTTP_PROXY:-http://127.0.0.1:7898}"
if command -v conda >/dev/null 2>&1; then
  conda install -y -c bioconda -c conda-forge diamond
else
  echo "Please install DIAMOND via conda (conda install -c bioconda diamond) or your system package manager."
  exit 1
fi
