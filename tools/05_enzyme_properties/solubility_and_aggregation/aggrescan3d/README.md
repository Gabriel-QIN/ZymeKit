# Aggrescan3D

![Aggrescan3D Banner](assets/banner.jpg)

**Aggrescan3D** (A3D) is a structure-based method for predicting protein aggregation propensity directly from 3D atomic coordinates rather than linear sequence alone. By accounting for solvent exposure and 3D spatial clustering, it avoids false positives from buried hydrophobic core residues and pinpoints genuine surface-exposed aggregation patches.

Aggrescan3D computes each residue's relative solvent-accessible surface area ($\text{RSA}_i$, capped to `[10, 55]`) with FreeSASA (`naccess` radii) and weights its intrinsic Aggrescan propensity $a_i$ (or a pH-dependent scale when `ph` is supplied) to obtain a surface-weighted score $S_{\text{sup}}(i)$. Exposed neighbors $j$ within a sphere of radius $D$ (`distance`) are then combined with exponential distance decay so positive A3D scores flag aggregation-prone patches and negative scores indicate solubility-promoting regions:

$$
S_{\text{A3D}}(i) = S_{\text{sup}}(i) + \sum_{\substack{j \neq i \\ d_{ij} < D}} S_{\text{sup}}(j) \cdot 1.2915 \cdot \exp\!\left(-\frac{2.56}{D}\, d_{ij}\right)
$$

In enzyme discovery and engineering, Aggrescan3D is used to map aggregation-prone surface patches on folded structures, compare residue-level aggregation profiles across pH values, and prioritize surface hydrophobic residues for solubility-enhancing mutagenesis.

**In ZymeKit:** This wrapper executes CPU-only static Aggrescan3D scoring (`operation="predict"`) on a PDB file using the Python 3 port (`aggrescan3d_py3`) and bundled FreeSASA 2.0.3, with optional `chain`, `distance`, `ph`, and `output_dir` export, returning per-residue scores, summary statistics, and the top 10 aggregation-prone residues.

## Installation & Model Weights

This standalone toolkit requires no model weights. It runs in CPU-only static mode using the Python 3 port checkout at `data/enzyme_properties/solubility_and_aggregation/aggrescan3d/upstream/` (commit `eb25fe6af97dfc64ed0e199b055f5ecf73f35a47`) and its prebuilt Linux x86-64 `freesasa` 2.0.3 binary.

**Reuse check (verified Conda environment)**:

```bash
# Reuses existing zymeforge env (Python 3.11.17, numpy 1.26.4, matplotlib 3.11.2, requests 2.34.2, setuptools 81.0.0)
PYTHON_BIN=/path/to/local_env ./install.sh --check
```

**Environment variables**:

- `AGGRESCAN3D_UPSTREAM` (or `AGGRESCAN3D_DATA`): optional override pointing to the `aggrescan3d_py3` checkout containing `aggrescan/__main__.py`.
- `TOOL_PREFIX`: target Conda/venv prefix if installing `requirements.txt` into a fresh environment with `./install.sh`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run aggrescan3d --example
python zymekit.py run aggrescan3d --file tools/enzyme_properties/solubility_and_aggregation/aggrescan3d/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/solubility_and_aggregation/aggrescan3d
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `"predict"` | Static-mode Aggrescan3D scoring (`"predict"`). |
| `pdb_path` | `string` | Yes | — | Path to input PDB file (absolute, relative to cwd, or relative to toolkit dir). |
| `chain` | `string \| null` | No | `null` | Optional single-character chain ID to score. If `null`, all chains are scored. |
| `distance` | `number` | No | `10.0` | Spatial aggregation sphere radius in Å (`[1.0, 30.0]`, original `-D`). |
| `ph` | `number \| null` | No | `null` | Optional pH in `(0, 14]` for the pH-dependent A3D scale (original `-ph`). |
| `output_dir` | `string \| null` | No | `null` | Optional directory to save `A3D.csv`, `A3D_summary.json`, `output.pdb`, and plots. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"predict"`. |
| `backend` | `string` | Execution backend identifier (`"aggrescan3d_py3+freesasa"`). |
| `inference_executed` | `boolean` | Always `true` when scoring completes. |
| `pdb_path` | `string` | Resolved path to input PDB file. |
| `chain` | `string` | Selected chain ID or `"All"`. |
| `distance` | `number` | Sphere radius used in Å. |
| `ph` | `number \| null` | pH value used, or `null` for standard scale. |
| `residue_count` | `integer` | Number of scored residues. |
| `summary` | `object` | `All` and per-chain `min_value`, `max_value`, `total_value`, and `avg_value`. |
| `top_aggregation_prone` | `array` | Top 10 residues sorted by descending A3D score. |
| `residues` | `array` | Per-residue `{chain, residue, residue_name, score}` records. |
| `output_dir` | `string \| null` | Directory containing saved artifacts, if requested. |
| `output_pdb` | `string \| null` | Path to saved `output.pdb` (scores in B-factor column), if requested. |
| `output_csv` | `string \| null` | Path to saved `A3D.csv`, if requested. |

## Limitations & Troubleshooting

- **Hardware**: CPU-only; no GPU required. Static scoring on `1ubi.pdb` (76 residues) completes in ~1 second.
- **Static mode only**: This standalone wrapper runs static scoring with FreeSASA. Dynamic mode (`CABS-flex`), energy minimization, and mutation modeling require separately licensed/installed third-party tools (FoldX, CABS-flex, MODELLER) and are not enabled here.
- **Original `END`-line bug with `-C`**: Original `aggrescan/pdb.py` indexes `line[21]` on `^END|^TER` lines when `-C` is set, raising `IndexError` on PDB files with a short `END` line. `api.py` avoids this without modifying original by pre-filtering single-chain requests into a temporary PDB file.
- **`pkg_resources` deprecation warning**: `aggrescan3d_py3` imports `pkg_resources`; `setuptools<82` is required (already satisfied by `zymeforge`'s `setuptools 81.0.0`).
- **License discrepancy**: The original Bitbucket repository and the Python 3 port carry an MIT license, whereas PyPI `aggrescan3d 1.0.2` metadata describes noncommercial terms. Review applicable terms before redistribution.
- **Former webserver URL**: The old A3D2 URL now redirects to Aggrescan4D; cite the 2019 A3D standalone paper and pinned repositories below when identifying A3D results.

## Sources & Citation

**Source**:
- https://github.com/seanrjohnson/aggrescan3d_py3
- https://biocomp.chem.uw.edu.pl/A3D2/
- https://doi.org/10.1093/nar/gkz321
- https://doi.org/10.1093/bioinformatics/btz143

**License**: MIT in repository (and aggrescan3d_py3 port), conflicting PyPI 1.0.2 metadata

**Citation**:
```bibtex
@article{kuriata2019aggrescan3d,
  author = {Kuriata, Aleksander and Iglesias, Valentin and Pujols, Jordi and Kurcinski, Mateusz and Kmiecik, Sebastian and Ventura, Salvador},
  title = {{Aggrescan3D} ({A3D}) 2.0: prediction and engineering of protein solubility},
  journal = {Nucleic Acids Research},
  volume = {47},
  number = {W1},
  pages = {W300--W307},
  year = {2019},
  doi = {10.1093/nar/gkz321},
  url = {https://doi.org/10.1093/nar/gkz321}
}
```
