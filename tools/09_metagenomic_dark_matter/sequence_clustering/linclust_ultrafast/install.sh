#!/usr/bin/env bash
set -euo pipefail
if [[ "${1:-}" == "--check" ]]; then
  command -v mmseqs >/dev/null 2>&1
  echo "[OK] mmseqs binary available: $(command -v mmseqs)"
  exit 0
fi
echo "Install MMseqs2 via conda: conda install -c conda-forge -c bioconda mmseqs2"
