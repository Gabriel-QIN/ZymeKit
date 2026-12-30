#!/usr/bin/env bash
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_DIR="${PLACER_ENV:-$TOOL_DIR/env}"
REPO_DIR="${PLACER_HOME:-$TOOL_DIR/upstream}"

if [[ "${1:-}" == "--check" ]]; then
  if [[ -f "$REPO_DIR/run_PLACER.py" && -f "$REPO_DIR/weights/PLACER_model_1.pt" && -x "$ENV_DIR/bin/python" ]]; then
    echo "READY: $REPO_DIR (python: $ENV_DIR/bin/python)"
    exit 0
  else
    echo "MISSING: PLACER repo/weights ($REPO_DIR) or python env ($ENV_DIR)" >&2
    exit 1
  fi
fi

CONDA_BIN="$(command -v mamba || command -v conda || true)"
if [[ -z "$CONDA_BIN" ]]; then
  echo "mamba or conda is required to install PLACER." >&2
  exit 1
fi

if [[ ! -d "$REPO_DIR/.git" ]]; then
  mkdir -p "$(dirname "$REPO_DIR")"
  git clone --depth 1 https://github.com/baker-laboratory/PLACER.git "$REPO_DIR"
fi

if [[ ! -d "$ENV_DIR" ]]; then
  "$CONDA_BIN" create -y -p "$ENV_DIR" python=3.10 pip openbabel
fi

"$ENV_DIR/bin/pip" install --no-cache-dir torch==2.3.1 torchvision==0.18.1 --index-url https://download.pytorch.org/whl/cu121
"$ENV_DIR/bin/pip" install --no-cache-dir dgl -f https://data.dgl.ai/wheels/torch-2.3/cu121/repo.html
"$ENV_DIR/bin/pip" install --no-cache-dir "numpy<2" e3nn==0.5.4 opt_einsum==3.4.0 networkx pandas==2.2.3 scipy tqdm pyyaml
"$ENV_DIR/bin/pip" install --no-cache-dir "git+https://github.com/NVIDIA/DeepLearningExamples.git#subdirectory=DGLPyTorch/DrugDiscovery/SE3Transformer"
echo "Installed PLACER at $REPO_DIR using environment $ENV_DIR"
