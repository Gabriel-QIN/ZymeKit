# P2Rank

Predict ligand-binding pockets on protein surfaces using a random-forest classifier over local chemical/geometric features. Upstream: [P2Rank](https://github.com/rdk/p2rank).

## What It Does
- Accepts a PDB/mmCIF structure.
- Returns ranked binding pockets with center coordinates, scores, probabilities, and pocket-lining residues.
- Use cases: blind docking box placement, apo-structure binding-site discovery, and enzyme cofactor pocket prediction.

## How It Works
Samples solvent-accessible surface (SAS) points around the protein, extracts local atomic and physicochemical descriptors $\mathbf{x}_s$, scores each point with a trained random forest ensemble of $T$ trees, and clusters high-scoring points into ranked pockets.

$$P(\text{ligand} \mid \mathbf{x}_s) = \frac{1}{T} \sum_{t=1}^{T} h_t(\mathbf{x}_s)$$

## Installation & Model Weights
When set, `TOOL_PREFIX` must be nonempty. Relative paths resolve from the calling directory in both modes. Unset it to check `PYTHON_BIN` instead.

Run `./install.sh` to reuse a compatible Python or set `TOOL_PREFIX` to select a dedicated Conda environment. A selected prefix takes precedence over `PYTHON_BIN`. The installer tests existing environments without changing them. Set `HTTPS_PROXY` or `https_proxy` before downloading packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-p2rank-reader"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

`--check` only runs the version and reader tests. To check a different interpreter, unset `TOOL_PREFIX` and run `PYTHON_BIN=python3 ./install.sh --check`.

Python 3.10+. Tested with python=3.13 and Python standard library only. No model or database is loaded.

## Quickstart
```python
# 1. Unified Python API (from repo root)
from zyme_tools import call
result = call("p2rank", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zyme_tools.py call p2rank --input tools/structure_analysis/binding_pockets_and_tunnels/p2rank/examples/request.json

# 3. Standalone api.py (from this tool directory)
python api.py < examples/request.json

# 4. Interactive notebook
jupyter notebook example.ipynb
```

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| — | — | — | — | See `schema.json` |

| Output Field | Type | Description |
|---|---|---|
| `result` | object | Tool-specific result payload; see `schema.json` |

## Limitations & Troubleshooting
CPU only. Tested on Linux x86_64. The report is held in memory.

No structure processing, pocket prediction or site assignment is performed. A header-only export returns null ranges. Example rows are illustrative parser inputs. No upstream inference is claimed.

For an order error, use the original unfiltered predictions file or disable order checking for a subset.

## Sources, License, and Citation

### Sources

```yaml
format: README.md, prediction CSV output
source: https://github.com/rdk/p2rank
version: 2.5.1
```

### License

```yaml
data: Use authorized reports only.
redistribution: Review upstream terms before redistribution.
reference: https://github.com/rdk/p2rank
upstream: MIT
weights: unused
```

### Citation

```bibtex
@misc{p2rank,
  title = {P2Rank 2.5.1},
  howpublished = {\url{https://github.com/rdk/p2rank}}
}
```
