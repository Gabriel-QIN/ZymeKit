# ColabDock

![ColabDock Banner](assets/banner.jpg)

Protein-protein complex docking with optional experimental restraints using [ColabDock](https://github.com/pengzhangzhi/ColabDock) and local AlphaFold2-Multimer parameters.

## Local assets

- Repository: set `COLABDOCK_REPO_DIR` (defaults to `upstream/`)
- Weights: set `COLABDOCK_PARAMS_DIR` (defaults to `data/params/`)
- Conda Python: set `COLABDOCK_PYTHON`

Override with `COLABDOCK_REPO_DIR`, `COLABDOCK_PARAMS_DIR`, and `COLABDOCK_PYTHON`.

## Usage

```bash
CUDA_VISIBLE_DEVICES=0 "$COLABDOCK_PYTHON" api.py < examples/request.json
```
