# DiffDock

Diffusion-based blind protein-ligand docking wrapping [DiffDock](https://github.com/gcorso/DiffDock) (`inference.py`).

## Local assets

- Repository: set `DIFFDOCK_REPO_DIR` (defaults to `upstream/`)
- Compatible Python env: set `DIFFDOCK_PYTHON` (PyTorch 2.4.0+cu121, PyG 2.8.1, e3nn 0.5.1, RDKit)
- Required external checkpoints: DiffDock v1.1 `workdir/v1.1/score_model` and `workdir/v1.1/confidence_model` (set `DIFFDOCK_MODEL_DIR` and `DIFFDOCK_CONFIDENCE_MODEL_DIR`).

## Status note

Requires a local DiffDock source checkout (`DIFFDOCK_REPO_DIR`) and pretrained `workdir/v1.1/{score_model,confidence_model}` checkpoints (`DIFFDOCK_MODEL_DIR`, `DIFFDOCK_CONFIDENCE_MODEL_DIR`). Calling `api.py` without them returns a clean error without triggering downloads or stubs.

## Usage

```bash
DIFFDOCK_MODEL_DIR=/path/to/score_model \
DIFFDOCK_CONFIDENCE_MODEL_DIR=/path/to/confidence_model \
CUDA_VISIBLE_DEVICES=0 \
"$DIFFDOCK_PYTHON" api.py < examples/request.json
```
