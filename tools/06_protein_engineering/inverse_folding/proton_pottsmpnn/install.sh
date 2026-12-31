#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../../.." && pwd)"
DATA_DIR="${PROTON_POTTSMPNN_DATA:-${REPO_ROOT}/data/protein_engineering/inverse_folding/proton_pottsmpnn}"
UPSTREAM_DIR="${DATA_DIR}/upstream"

py="${PYTHON_BIN:-python3}"
if [[ -n "${TOOL_PREFIX:-}" && -x "${TOOL_PREFIX}/bin/python" ]]; then
  py="${TOOL_PREFIX}/bin/python"
fi

if [[ "${1:-}" == "--check" ]]; then
  echo "Checking Proton-PottsMPNN environment with: ${py}"
  "${py}" -c "
import os, shutil, sys
print('Python:', sys.version.split()[0])
if sys.version_info[:2] != (3, 12):
    print('WARNING: Upstream mpnn/foundry requires Python 3.12 (>=3.12,<3.13).')
for mod in ('torch', 'mpnn', 'foundry', 'flaml', 'atomworks'):
    try:
        __import__(mod)
        print(f'  {mod}: OK')
    except Exception as e:
        print(f'  {mod}: MISSING ({type(e).__name__})')
hb = os.environ.get('HBPLUS_PATH') or shutil.which('hbplus')
print('HBPLUS:', hb if hb else 'MISSING (set HBPLUS_PATH=/path/to/hbplus)')
"
  "${py}" -B "${SCRIPT_DIR}/test_api.py"
  exit 0
fi

cat <<EOF
Proton-PottsMPNN requires:
  1. Python 3.12 (>=3.12,<3.13)
  2. Upstream foundry package + extras installed from:
       ${UPSTREAM_DIR}
     using upstream ./install.sh (creates a uv venv with foundry + FLAML + atomworks<3)
  3. External HBPLUS binary built from source and exported via:
       export HBPLUS_PATH=/absolute/path/to/hbplus
  4. Bundled checkpoint (already present after cloning upstream):
       ${UPSTREAM_DIR}/checkpoints/potts_v6_afdb_edge_his0.3_acid0.06/epoch-0125.ckpt

Run '${SCRIPT_DIR}/install.sh --check' to verify your environment.
EOF
