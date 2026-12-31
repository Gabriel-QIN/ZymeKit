# NetNGlyc

![NetNGlyc Banner](assets/banner.jpg)

**NetNGlyc** is an N-linked glycosylation sequon predictor and structural risk analyzer for proteins and industrial enzymes. Because eukaryotic hosts such as *Pichia pastoris* and *Trichoderma reesei* attach bulky N-glycans to `N-X-S/T` motifs, identifying exposed sequons near catalytic pockets is essential before heterologous expression.

NetNGlyc scans sequences for canonical `N-X-S/T` ($X \ne \text{P}$) and optional non-canonical `N-X-C` motifs, evaluates Gupta & Brunak consensus propensity rules—incorporating higher glycosylation efficiency for `N-X-T` over `N-X-S`, strong `+3` proline inhibition (`N-X-S/T-P`), `+1` steric/electrostatic preferences, and N/C-terminal boundary penalties—and outputs per-site potentials and 9-member jury agreement scores:

$$P_{\text{N-Glyc}}(i) = \text{clip}\!\left(P_0(\text{S/T/C}) + \Delta_{+1} + \Delta_{+3}^{\text{Pro}} + \Delta_{\text{term}},\; 0.01,\; 0.99\right)$$

When a 3D structure is supplied, FreeSASA relative solvent accessibility ($\text{RSA}_{\text{Asn}}$) distinguishes exposed surface sequons from buried core sites, and heavy-atom distances to catalytic residues flag active-site steric occlusion risk alongside conservative knock-out mutations (`N→Q`, `N→D`, `S/T→A`).

**In ZymeKit:** This wrapper executes CPU-only NetNGlyc consensus scoring (`operation="predict"`) on amino-acid sequences or PDB/mmCIF structures with FreeSASA accessibility and active-site proximity risk assessment (`HIGH`, `MODERATE`, `LOW`, `NONE`).

## Installation & Model Weights

This toolkit requires no model weights. It runs on CPU using Python (`biopython`, `freesasa`, `numpy`, and `matplotlib`).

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
python zymekit.py verify netnglyc
python zymekit.py run netnglyc --example
python zymekit.py run netnglyc --file tools/enzyme_properties/post_translational_modification/netnglyc/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/post_translational_modification/netnglyc
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence` | `string \| null` | No | `null` | Amino-acid sequence (used in sequence mode or validated against structure). |
| `pdb_path` | `string \| null` | No | `null` | Path to PDB or mmCIF structure file (mutually exclusive with `pdb`). |
| `pdb` | `string \| null` | No | `null` | Inline PDB coordinate text. |
| `chain` | `string \| null` | No | `null` | Optional single-character chain ID to evaluate. |
| `active_site_residues` | `array \| null` | No | `null` | Optional 1-based catalytic residue IDs for 3D pocket-distance risk flagging. |
| `active_site_radius` | `number` | No | `12.0` | Distance cutoff in Å (`[2.0, 50.0]`) for `HIGH` active-site risk. |
| `score_threshold` | `number` | No | `0.50` | Consensus propensity threshold (`[0.0, 1.0]`) for positive prediction. |
| `rsa_threshold` | `number` | No | `0.20` | Minimum Asn RSA (`[0.0, 1.0]`) to classify a site as surface-exposed. |
| `include_nxc` | `boolean` | No | `false` | Also report non-canonical `N-X-C` sequons. |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"predict"`. |
| `backend` | `string` | Backend identifier (`"netnglyc-consensus+freesasa"` or `"netnglyc-consensus"`). |
| `mode` | `string` | `"structure"` or `"sequence"`. |
| `sequence_length` | `integer` | Length of scanned protein sequence. |
| `sequence` | `string` | Canonical protein sequence analyzed. |
| `score_threshold` | `number` | Propensity threshold used. |
| `rsa_threshold` | `number \| null` | Surface RSA threshold used, or `null`. |
| `active_site_radius` | `number \| null` | Active-site proximity cutoff in Å, or `null`. |
| `total_sequons` | `integer` | Total candidate sequons detected. |
| `predicted_glycosylated_count` | `integer` | Count of sequons meeting `score_threshold`. |
| `high_risk_count` | `integer` | Count of exposed glycosylated sites within `active_site_radius` of catalytic residues. |
| `sites` | `array` | Per-site consensus score, jury agreement, RSA, active-site distance, risk tier, and knock-out mutations. |

## Limitations & Troubleshooting

- **Hardware**: CPU-only; scanning barley alpha-amylase (`1AMY.pdb`, 403 residues) completes in ~0.1 seconds.
- **Signal peptide context**: NetNGlyc assumes the protein enters the ER/secretory pathway; cytoplasmic proteins lacking a signal peptide are not glycosylated *in vivo* despite having `N-X-S/T` motifs.
- **Knock-out design**: Proposed `N→Q`, `N→D`, or `S/T→A` mutations remove the sequon chemically; verify structural stability with FoldX or ThermoMPNN prior to expression.

## Sources & Citation

**Source**:
- https://services.healthtech.dtu.dk/services/NetNGlyc-1.0/
- https://doi.org/10.1142/9789812799623_0029

**License**: DTU Health Tech academic terms for NetNGlyc methodology; standalone consensus scanner in ZymeKit under repository license

**Citation**:
```bibtex
@inproceedings{gupta2002prediction,
  author = {Gupta, Ramneek and Brunak, Søren},
  title = {Prediction of glycosylation across the human proteome and the correlation to protein function},
  booktitle = {Pacific Symposium on Biocomputing},
  volume = {7},
  pages = {310--322},
  year = {2002},
  doi = {10.1142/9789812799623_0029}
}
```
