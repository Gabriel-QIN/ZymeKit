# Protenix

Biomolecular complex structure prediction wrapping [Protenix](https://github.com/bytedance/Protenix) (`runner/inference.py`).

## Local assets

- Repository: set `PROTENIX_REPO_DIR` (defaults to `upstream/`)
- Required external weights: `model_v1.pt` (set `PROTENIX_CHECKPOINT` or `checkpoint_path`)
- Required Python env: set `PROTENIX_PYTHON` to a Conda Python environment with PyTorch + CUDA and Protenix dependencies installed.

## Status note

Requires a local Protenix source checkout (`PROTENIX_REPO_DIR`), Conda environment (`PROTENIX_PYTHON`), and `model_v1.pt` checkpoint (`PROTENIX_CHECKPOINT`). Calling `api.py` without them returns a clean error without falling back to stubs or remote execution.

## Usage

```bash
PROTENIX_PYTHON=/path/to/env/bin/python \
PROTENIX_CHECKPOINT=/path/to/model_v1.pt \
CUDA_VISIBLE_DEVICES=0 python3 api.py < examples/request.json
```
