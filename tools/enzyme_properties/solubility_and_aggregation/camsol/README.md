# CamSol

![CamSol Banner](assets/banner.jpg)

**CamSol** is a biophysical solubility predictor that computes intrinsic sequence-level and structure-corrected surface solubility profiles for folded proteins and enzymes. By combining residue-level physicochemical propensities with solvent accessibility and 3D spatial clustering, it separates buried hydrophobic cores from genuine solvent-exposed aggregation hotspots.

CamSol evaluates each amino acid's intrinsic solubility propensity from hydrophobicity, pH-dependent side-chain charge, and secondary-structure tendencies, smooths the sequence profile across a 7-residue sliding window with flanking charged-gatekeeper and alternating-hydrophobic pattern terms, and optionally projects scores onto a 3D PDB/mmCIF structure using FreeSASA relative solvent accessibility ($\text{RSA}_i$) and a 10 Å spatial neighborhood patch:

$$S_i^{\text{struct}} = \left(0.25 + 0.75\,\text{RSA}_i\right)\left[0.55\, S_i^{\text{intr}} + 0.45 \frac{\sum_{j \neq i,\, d_{ij} \le R} w_{ij}\,\text{RSA}_j\, S_j^{\text{intr}}}{\sum_{j \neq i,\, d_{ij} \le R} w_{ij}\,\text{RSA}_j}\right]$$

In enzyme discovery and engineering, CamSol is used to screen candidate sequences for soluble recombinant expression, identify exposed hydrophobic surface patches on folded structures, and propose rational surface point mutations that increase solubility without mutating catalytic residues.

**In ZymeKit:** This wrapper executes CPU-only CamSol intrinsic and structure-based solubility profiling (`operation="predict"`) using FreeSASA (with BioPython Shrake–Rupley fallback), supporting sequence-only or PDB/mmCIF inputs, pH modulation, protected residue masks (`exclude_positions`), and ranked surface solubility-enhancing mutation suggestions.

## Installation & Model Weights

This toolkit requires no pretrained neural weights. It runs on CPU using Python (`biopython`, `freesasa`, `numpy`, and `matplotlib`).

```bash
# Check an existing environment containing biopython, freesasa, and numpy
PYTHON_BIN=/path/to/env/bin/python ./install.sh --check
```

To install dependencies into an existing prefix:

```bash
TOOL_PREFIX=/path/to/env ./install.sh
```

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify camsol
python zymekit.py run camsol --example
python zymekit.py run camsol --file tools/enzyme_properties/solubility_and_aggregation/camsol/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/solubility_and_aggregation/camsol
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string \| null` | No | `null` | Amino-acid sequence (used in sequence mode or validated against structure). |
| `pdb_path` | `string \| null` | No | `null` | Path to PDB or mmCIF structure file (mutually exclusive with `pdb`). |
| `pdb` | `string \| null` | No | `null` | Inline PDB structure text. |
| `chain` | `string \| null` | No | `null` | Optional single-character chain ID to isolate. |
| `ph` | `number` | No | `7.0` | Solution pH in `(0, 14]` for side-chain charge calculation. |
| `window_size` | `integer` | No | `7` | Odd smoothing window size (`[3, 15]`). |
| `radius` | `number` | No | `10.0` | 3D spatial neighborhood radius in Å (`[4.0, 20.0]`). |
| `rsa_threshold` | `number` | No | `0.20` | Minimum RSA to classify a residue as solvent-exposed (`[0.0, 1.0]`). |
| `suggest_mutations` | `boolean` | No | `true` | Generate candidate solubility-enhancing surface point mutations. |
| `exclude_positions` | `array \| null` | No | `null` | Optional 1-based residue positions protected from mutation suggestions. |
| `top_n` | `integer` | No | `10` | Maximum number of hotspots and mutation suggestions returned (`[1, 50]`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"predict"`. |
| `backend` | `string` | Backend identifier (`"camsol+freesasa"` or `"camsol-sequence"`). |
| `mode` | `string` | `"structure"` or `"sequence"`. |
| `sequence_length` | `integer` | Number of scored canonical amino-acid residues. |
| `sequence` | `string` | Canonical amino-acid sequence analyzed. |
| `ph` | `number` | Solution pH used. |
| `window_size` | `integer` | Intrinsic sliding-window length used. |
| `radius` | `number \| null` | Spatial patch radius in Å (structure mode) or `null`. |
| `rsa_threshold` | `number \| null` | Surface RSA threshold (structure mode) or `null`. |
| `intrinsic_solubility_score` | `number` | Global sequence-level CamSol intrinsic solubility score. |
| `surface_solubility_score` | `number \| null` | Global structure-corrected surface solubility score, or `null`. |
| `low_solubility_residue_count` | `integer` | Count of residues with intrinsic score below `-1.0`. |
| `hotspots` | `array` | Top `top_n` lowest-solubility (exposed, if structured) residues. |
| `mutation_suggestions` | `array` | Ranked single-point substitutions improving local/protein solubility. |
| `residues` | `array` | Per-residue `{position, chain, aa, intrinsic_score, rsa, structural_score}`. |

## Limitations & Troubleshooting

- **Hardware**: CPU-only; scoring ubiquitin (`1ubi.pdb`, 76 residues) completes in under 0.2 seconds.
- **Canonical residues**: Non-standard residues and heteroatoms are skipped when parsing structures; supply `exclude_positions` to protect catalytic residues during mutation design.
- **Relative scoring**: CamSol scores rank solubility propensity within a family or variant panel; mutation suggestions should be filtered for structural stability (e.g., FoldX or ThermoMPNN) before wet-lab testing.

## Sources & Citation

**Source**:
- https://www-cohsoftware.ch.cam.ac.uk/index.php/camsolintrinsic
- https://doi.org/10.1016/j.jmb.2014.09.026
- https://doi.org/10.1038/nprot.2017.072

**License**: Academic / non-commercial CamSol web server terms; standalone biophysical implementation in ZymeKit under repository license

**Citation**:
```bibtex
@article{sormanni2015camsol,
  author = {Sormanni, Pietro and Aprile, Francesco A. and Vendruscolo, Michele},
  title = {The {CamSol} method of rational design of protein mutants with enhanced solubility},
  journal = {Journal of Molecular Biology},
  volume = {427},
  number = {2},
  pages = {478--490},
  year = {2015},
  doi = {10.1016/j.jmb.2014.09.026}
}
```
