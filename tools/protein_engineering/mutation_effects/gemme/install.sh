#!/usr/bin/env bash
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  py="${TOOL_PREFIX}/bin/python"
else
  py="${PYTHON_BIN:-python3}"
fi

if [[ "${1:-}" == "--check" ]]; then
  env_bin="$(dirname "$py")"
  PATH="${env_bin}:$PATH" "$py" -c "import shutil; assert shutil.which('java') and shutil.which('Rscript') and shutil.which('muscle'); print('gemme runtime deps OK')"
  PATH="${env_bin}:$PATH" Rscript -e "library(seqinr); library(RColorBrewer); cat('R seqinr/RColorBrewer OK\n')"
  cd "$TOOL_DIR"
  PATH="${env_bin}:$PATH" "$py" -B test_api.py
  exit 0
fi

echo "Install Python 3.11, OpenJDK, R (seqinr, RColorBrewer), and MUSCLE 3.8, set GEMME_DATA to the GEMME+JET2 directory, and run: $0 --check"
