#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON_BIN:-${TOOL_PREFIX:+$TOOL_PREFIX/bin/python}}"
PY="${PY:-python3}"

if [[ "${1:-}" == "--check" ]]; then
  "$PY" -c "import mace, ase, torch; print('mace', mace.__version__, 'cuda', torch.cuda.is_available())"
  "$PY" -B "$HERE/test_api.py"
  exit 0
fi

if [[ -z "${TOOL_PREFIX:-}" ]]; then
  echo "Usage: $0 --check  (or set TOOL_PREFIX=/path/to/env [MACE_OFF_DATA=/path/to/weights] to install)" >&2
  exit 1
fi

mamba create -y -p "$TOOL_PREFIX" --override-channels -c conda-forge python=3.11 pip
"$TOOL_PREFIX/bin/pip" install --no-cache-dir "torch>=2.5,<2.12" --index-url "${TORCH_INDEX_URL:-https://download.pytorch.org/whl/cu124}"
"$TOOL_PREFIX/bin/pip" install --no-cache-dir -r "$HERE/requirements.txt"

WEIGHT_DIR="${MACE_OFF_DATA:-$HERE/data}"
mkdir -p "$WEIGHT_DIR"
for sz in small medium; do
  if [[ ! -f "$WEIGHT_DIR/MACE-OFF23_${sz}.model" ]]; then
    curl -fSL "https://github.com/ACEsuit/mace-off/raw/main/mace_off23/MACE-OFF23_${sz}.model" \
      -o "$WEIGHT_DIR/MACE-OFF23_${sz}.model"
  fi
done

MACE_OFF_DATA="$WEIGHT_DIR" "$TOOL_PREFIX/bin/python" -B "$HERE/test_api.py"
