# P2Rank

![P2Rank Banner](assets/banner.jpg)

Predict ligand-binding pockets on protein surfaces using a random-forest classifier over local chemical/geometric features.

## What It Does

**P2Rank** is a fast, machine-learning ligand-binding site predictor that scores local chemical and geometric neighborhoods directly on a protein's solvent-accessible surface. Unlike purely geometric cavity finders that can struggle on shallow or open *apo* pockets, P2Rank consistently ranks true binding sites near the top across standard benchmarks, making it well suited for blind docking box placement, *apo*-structure pocket discovery, and enzyme cofactor site prediction.

**Supported operations in ZymeKit:**
- Accepts a PDB or mmCIF structure and returns ranked binding pockets with center coordinates, scores, calibrated probabilities, and pocket-lining residue lists.

**Scientific use cases:**
- Setting accurate blind-docking box coordinates when no co-crystallized ligand is available.
- Discovering cryptic or *apo*-state small-molecule and cofactor binding pockets on enzyme structures.
- Prioritizing pocket-lining residues for focused mutagenesis or active-site comparison.

## How It Works

P2Rank distributes sample points evenly across the protein's solvent-accessible surface (SAS) and computes a local physicochemical and geometric feature vector $\mathbf{x}_s$ describing the nearby atomic environment (such as hydrophobicity, aromaticity, hydrogen-bond donors/acceptors, and local protrusion). A trained random-forest ensemble of $T$ decision trees predicts the ligandability probability of each surface point. High-scoring points are then clustered into coherent binding pockets and ranked by aggregated score to yield center coordinates and lining residues.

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
from zymekit import call
result = call("p2rank", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call p2rank --input tools/structure_analysis/binding_pockets_and_tunnels/p2rank/examples/request.json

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

No structure processing, pocket prediction or site assignment is performed. A header-only export returns null ranges. Example rows are illustrative parser inputs. No original inference is claimed.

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
redistribution: Review original terms before redistribution.
reference: https://github.com/rdk/p2rank
weights: unused
```

### Citation

```bibtex
@misc{p2rank,
  title = {P2Rank 2.5.1},
  howpublished = {\url{https://github.com/rdk/p2rank}}
}
```
