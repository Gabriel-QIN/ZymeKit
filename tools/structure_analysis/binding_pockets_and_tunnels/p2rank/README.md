# P2Rank

![P2Rank Banner](assets/banner.jpg)

**P2Rank** is a fast machine-learning ligand-binding site predictor that scores local chemical and geometric neighborhoods directly on a protein's solvent-accessible surface. Unlike purely geometric cavity finders that can struggle on shallow or open *apo* pockets, it ranks true small-molecule binding sites reliably without requiring a co-crystallized ligand.

P2Rank distributes sample points evenly across the protein's solvent-accessible surface and computes a local physicochemical and geometric feature vector $\mathbf{x}_s$ describing the nearby atomic environment (such as hydrophobicity, aromaticity, hydrogen-bond donors and acceptors, and local protrusion). A trained random-forest ensemble of $T$ decision trees predicts each surface point's ligandability probability, and high-scoring points are clustered into ranked binding pockets with center coordinates and lining residues:

$$P(\text{ligand} \mid \mathbf{x}_s) = \frac{1}{T} \sum_{t=1}^{T} h_t(\mathbf{x}_s)$$

In enzyme discovery and engineering, P2Rank is used to determine blind-docking search-box coordinates on *apo* or predicted enzyme structures, discover putative substrate, cofactor, or allosteric binding pockets, and prioritize pocket-lining residues for focused mutagenesis.

**In ZymeKit:** This wrapper runs local P2Rank 2.5.1 (`prank`) with `operation="predict"` on inline PDB or mmCIF structure text (`structure`, `structure_format="pdb"` or `"cif"`) to return `pocket_count` and ranked `pockets`, or validates an existing predictions CSV report (`rows`, `score_range`, `probability_range`) with `operation="inspect_report"`.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run p2rank --example
python zymekit.py run p2rank --file tools/structure_analysis/binding_pockets_and_tunnels/p2rank/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/binding_pockets_and_tunnels/p2rank
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/rdk/p2rank

**Citation**:
```bibtex
@misc{p2rank,
  title = {P2Rank 2.5.1},
  howpublished = {\url{https://github.com/rdk/p2rank}}
}
```
