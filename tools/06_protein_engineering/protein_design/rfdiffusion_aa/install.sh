#!/usr/bin/env bash
set -euo pipefail

TOOL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_DIR="${RFDIFFUSION_AA_ENV:-$TOOL_DIR/env}"
REPO_DIR="${RFDIFFUSION_AA_HOME:-$TOOL_DIR/upstream}"
WEIGHTS_FILE="${RFDIFFUSION_AA_WEIGHTS:-$(dirname "$REPO_DIR")/weights/RFDiffusionAA_paper_weights.pt}"

if [[ "${1:-}" == "--check" ]]; then
  if [[ -f "$REPO_DIR/run_inference.py" && -d "$REPO_DIR/lib/rf2aa/rf2aa" && -f "$WEIGHTS_FILE" && -x "$ENV_DIR/bin/python" ]]; then
    echo "READY: $REPO_DIR (weights: $WEIGHTS_FILE)"
    exit 0
  else
    echo "MISSING: RFdiffusionAA repo ($REPO_DIR), weights ($WEIGHTS_FILE), or env ($ENV_DIR)" >&2
    exit 1
  fi
fi

CONDA_BIN="$(command -v mamba || command -v conda || true)"
if [[ -z "$CONDA_BIN" ]]; then
  echo "mamba or conda is required to install RFdiffusionAA." >&2
  exit 1
fi

if [[ ! -d "$REPO_DIR/.git" ]]; then
  mkdir -p "$(dirname "$REPO_DIR")"
  git clone --depth 1 https://github.com/baker-laboratory/rf_diffusion_all_atom.git "$REPO_DIR"
fi
if [[ ! -d "$REPO_DIR/lib/rf2aa/rf2aa" ]]; then
  rm -rf "$REPO_DIR/lib/rf2aa"
  git clone --depth 1 https://github.com/baker-laboratory/RoseTTAFold-All-Atom.git "$REPO_DIR/lib/rf2aa"
fi
mkdir -p "$(dirname "$WEIGHTS_FILE")"
if [[ ! -f "$WEIGHTS_FILE" ]]; then
  curl -fL -C - "http://files.ipd.uw.edu/pub/RF-All-Atom/weights/RFDiffusionAA_paper_weights.pt" -o "$WEIGHTS_FILE"
fi
if [[ ! -d "$ENV_DIR" ]]; then
  "$CONDA_BIN" create -y -p "$ENV_DIR" python=3.10 pip openbabel
fi
"$ENV_DIR/bin/pip" install --no-cache-dir torch==2.3.1 torchvision==0.18.1 --index-url https://download.pytorch.org/whl/cu121
"$ENV_DIR/bin/pip" install --no-cache-dir dgl -f https://data.dgl.ai/wheels/torch-2.3/cu121/repo.html
"$ENV_DIR/bin/pip" install --no-cache-dir "numpy<2" e3nn hydra-core omegaconf icecream assertpy opt_einsum scipy==1.11.4 biopython rdkit deepdiff pyrsistent tqdm einops decorator networkx pydantic pyyaml fire pandas==2.2.3
"$ENV_DIR/bin/pip" install --no-cache-dir "git+https://github.com/NVIDIA/DeepLearningExamples.git#subdirectory=DGLPyTorch/DrugDiscovery/SE3Transformer"
echo "Installed RFdiffusionAA at $REPO_DIR with weights $WEIGHTS_FILE"
