#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python_bin="${PYTHON_BIN:-python}"
case "${1:---check}" in
    --install) "$python_bin" -m pip install -r requirements.txt ;;
    --check) ;;
    *) echo "Use --check or --install" >&2; exit 2 ;;
esac
"$python_bin" -B - <<'PY'
from importlib.metadata import version
from importlib.util import find_spec
from api import verify_files

if version("rc-foundry") != "1.0.0" or not all(find_spec(s) for s in ("rf3", "hydra", "torch", "biotite")):
    raise RuntimeError("Expected the Foundry 1.0.0 RF3 environment")
verify_files()
print("Verified Foundry version and three reference digests.")
PY
