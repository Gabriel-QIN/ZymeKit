# Disulfide by Design 2

![Disulfide by Design 2 Banner](assets/banner.jpg)

**Disulfide by Design 2** (DbD2) is a structure-based protein engineering tool for identifying residue pairs whose backbone geometry can accommodate stabilizing engineered disulfide bridges. Introducing well-placed covalent cystine crosslinks decreases conformational entropy of the unfolded state and increases enzyme thermostability and organic-solvent tolerance.

DbD2 evaluates every residue pair $(i, j)$ separated by at least `min_seq_sep` sequence positions and within a $\text{C}_\beta\text{--}\text{C}_\beta$ distance threshold, constructs tetrahedral $\text{S}_\gamma$ positions ($r_{\text{C}_\beta\text{--S}_\gamma} = 1.81\text{ Å}$, $\angle\text{C}_\alpha\text{--C}_\beta\text{--S}_\gamma = 114.6^\circ$) over $\chi_1$ rotamer space, filters for $\text{S}_\gamma\text{--S}_\gamma$ distance ($\approx 2.03\text{ Å}$), $\text{C}_\beta\text{--S}_\gamma\text{--S}_\gamma$ angles ($\approx 104.2^\circ$), and disulfide dihedral $\chi_3 \approx \pm 87^\circ$, and ranks candidates using the DbD2 empirical torsion-plus-strain energy function:

$$E_{\text{DbD2}} = 2.0\left[1 + \cos(2\chi_3)\right] + E_{\text{bond}}(d_{\text{SS}}) + E_{\text{angle}}(\theta_i, \theta_j) + E_{\chi_1}(\chi_{1,i}, \chi_{1,j})$$

In enzyme discovery and engineering, Disulfide by Design 2 is used to nominate thermostabilizing cysteine-pair substitutions on flexible loops or domain interfaces, prioritize high-B-factor regions for rigidification, and validate disulfide geometry across designed or crystal structures.

**In ZymeKit:** This wrapper executes CPU-only DbD2 structural geometry and torsion-energy scanning (`operation="design"`) on a PDB or mmCIF structure, returning ranked residue pairs with $\text{C}_\beta\text{--C}_\beta$ and $\text{S}_\gamma\text{--S}_\gamma$ distances, $\chi_1$/$\chi_3$ angles, DbD2 energy in kcal/mol, mean B-factors, and suggested double-cysteine mutations.

## Installation & Model Weights

This toolkit requires no model weights. It runs on CPU using Python (`biopython`, `numpy`, and `matplotlib`).

```bash
# Check an existing environment containing biopython and numpy
PYTHON_BIN=/path/to/env/bin/python ./install.sh --check
```

To install dependencies into an existing prefix:

```bash
TOOL_PREFIX=/path/to/env ./install.sh
```

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py verify disulfide_by_design
python zymekit.py run disulfide_by_design --example
python zymekit.py run disulfide_by_design --file tools/protein_engineering/disulfide_engineering/disulfide_by_design/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/disulfide_engineering/disulfide_by_design
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string \| null` | No | `null` | Path to PDB or mmCIF structure file (mutually exclusive with `pdb`). |
| `pdb` | `string \| null` | No | `null` | Inline PDB coordinate text. |
| `chain` | `string \| null` | No | `null` | Optional single-character chain ID to scan. |
| `min_seq_sep` | `integer` | No | `6` | Minimum intra-chain residue separation (`[2, 100]`). |
| `cb_distance_max` | `number` | No | `5.5` | Maximum $\text{C}_\beta\text{--C}_\beta$ distance in Å (`[3.5, 8.0]`). |
| `chi3_tolerance_deg` | `number` | No | `30.0` | Maximum deviation around ideal $\chi_3 = \pm 87^\circ$ (`[5.0, 90.0]`). |
| `max_energy_kcal` | `number` | No | `5.0` | Maximum DbD2 energy cutoff in kcal/mol (`[0.5, 20.0]`). |
| `allow_interchain` | `boolean` | No | `false` | Allow candidate disulfides spanning separate chains. |
| `include_gly` | `boolean` | No | `false` | Include Glycine residues via virtual tetrahedral $\text{C}_\beta$ placement. |
| `max_results` | `integer` | No | `25` | Maximum number of ranked pairs returned (`[1, 200]`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Always `"design"`. |
| `backend` | `string` | Always `"dbd2-geometry"`. |
| `residue_count` | `integer` | Number of scannable residues parsed. |
| `chain` | `string` | Scanned chain ID or `"All"`. |
| `min_seq_sep` | `integer` | Sequence separation threshold used. |
| `cb_distance_max` | `number` | $\text{C}_\beta\text{--C}_\beta$ cutoff used in Å. |
| `chi3_tolerance_deg` | `number` | $\chi_3$ tolerance used in degrees. |
| `max_energy_kcal` | `number` | Energy cutoff used in kcal/mol. |
| `total_candidates` | `integer` | Total candidate disulfide pairs passing all filters. |
| `returned_candidates` | `integer` | Number of ranked pairs returned in `candidates`. |
| `candidates` | `array` | Ranked pairs with distances, $\chi_1$/$\chi_3$ angles, DbD2 energy, B-factor, and mutations. |

## Limitations & Troubleshooting

- **Hardware**: CPU-only; scanning ubiquitin (`1ubi.pdb`, 76 residues) completes in under 0.1 seconds.
- **Backbone rigidity**: DbD2 assumes a fixed backbone; candidates near flexible loops or Proline/Glycine residues should be cross-checked with FoldX or molecular dynamics after mutation.
- **No catalytic-site filtering**: Exclude candidates overlapping active-site residues manually or check distances against catalytic motifs before mutagenesis.

## Sources & Citation

**Source**:
- http://cptweb.cpt.wayne.edu/DbD2/
- https://doi.org/10.1186/1471-2105-14-346

**License**: Academic web service / methodology by Craig & Dombkowski (2013); standalone implementation in ZymeKit under repository license

**Citation**:
```bibtex
@article{craig2013disulfide,
  author = {Craig, Douglas B. and Dombkowski, Alan A.},
  title = {Disulfide by {Design} 2.0: a web-based tool for disulfide engineering in proteins},
  journal = {BMC Bioinformatics},
  volume = {14},
  pages = {346},
  year = {2013},
  doi = {10.1186/1471-2105-14-346}
}
```
