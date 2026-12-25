# Merizo

![Merizo Banner](assets/banner.jpg)

**Merizo** is a rapid and accurate deep-learning method for 3D protein domain segmentation that partitions experimental and predicted structures into compact structural domains, including discontinuous multi-segment domains.

Merizo encodes backbone atomic frames and pairwise residue distances using invariant point attention (IPA) with rotary positional embeddings, predicting per-residue domain co-membership via an affinity learning objective and estimating domain-level quality through predicted Intersection-over-Union ($\mathrm{pIoU}$):

$$\mathrm{pIoU}_d = \hat{q}_d \in [0, 1], \qquad \mathcal{D} = \mathrm{ConnectedComponents}\!\left(M_{\text{domain}} \odot \mathbf{1}[d_{ij} \le 8\,\text{\AA}]\right).$$

In enzyme discovery and protein engineering, Merizo helps delineate catalytic cores from regulatory, substrate-binding, or linker domains in multidomain enzymes and AlphaFold models prior to truncation, chimera design, or domain-level structural search.

**In ZymeKit:** This wrapper runs local Merizo inference on CPU or CUDA from either a PDB file (`pdb_path`) or inline PDB coordinates (`pdb_text`) for a selected `chain`, with configurable `length_cutoff`, iterative re-segmentation (`iterate`, `max_iterations`), and optional per-residue assignments (`return_indices`), returning `ndom`, `chopping`, `piou`, `domain_lengths`, and `domains`.

## Installation & Model Weights

Point `MERIZO_DATA` to a local checkout of [psipred/merizo](https://github.com/psipred/merizo) containing `predict.py` and `weights/weights_part_{0,1,2}.pt`. Run from this toolkit directory:

```bash
export MERIZO_DATA="/path/to/Merizo"
PYTHON_BIN=python bash install.sh --check
python example.py
```

For a fresh Conda environment, set `HTTPS_PROXY` if needed and run `bash install.sh` to install [requirements.txt](requirements.txt) into `$TOOL_PREFIX` or `$HOME/.conda/envs/enzyme-merizo`. Weights are never downloaded at runtime by the wrapper.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify merizo
python zymekit.py run merizo --example
python zymekit.py run merizo --file tools/structure_analysis/domain_segmentation/merizo/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/structure_analysis/domain_segmentation/merizo
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string \| null` | Conditional | `null` | Path to a local PDB file; provide exactly one of `pdb_path` or `pdb_text`. |
| `pdb_text` | `string \| null` | Conditional | `null` | Inline PDB coordinate text; provide exactly one of `pdb_path` or `pdb_text`. |
| `chain` | `string` | No | `'A'` | Target PDB chain identifier. |
| `length_cutoff` | `integer` | No | `200` | Residue length cutoff (50–2000) for iterative domain re-segmentation. |
| `iterate` | `boolean` | No | `false` | Enable iterative re-segmentation for domains exceeding `length_cutoff` residues. |
| `max_iterations` | `integer` | No | `3` | Maximum number of iterative re-segmentation passes (1–10). |
| `return_indices` | `boolean` | No | `false` | Include per-residue domain assignments and confidence scores. |
| `device` | `string` | No | `'cpu'` | Execution device (`'cpu'`, `'cuda'`, or `'auto'`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Fixed operation identifier (`'segment'`). |
| `model` | `string` | Model name (`'Merizo'`). |
| `inference_executed` | `boolean` | Always `true` when segmentation completes. |
| `device` | `string` | Resolved execution device (`'cpu'` or `'cuda'`). |
| `chain` | `string` | Target chain identifier processed. |
| `nres` | `integer` | Total scorable residues in the selected chain. |
| `nres_domain` | `integer` | Residues assigned to structural domains. |
| `nres_ndr` | `integer` | Non-domain residues (linker or disordered regions). |
| `ndom` | `integer` | Predicted domain count. |
| `chopping` | `string \| null` | Domain residue ranges (`, ` between domains, `_` between discontinuous segments). |
| `piou` | `number` | Global mean predicted IoU confidence in `[0, 1]`. |
| `domain_lengths` | `array<integer>` | Per-domain residue counts in `domains` order. |
| `domains` | `array<object>` | Per-domain `domain_id`, `range`, `segments`, `length`, and `piou`. |
| `residue_indices` | `array<object> \| null` | Per-residue assignments when `return_indices=true`, otherwise `null`. |

## Limitations & Troubleshooting

- **Hardware & Runtime:** Runs on CPU or CUDA GPU; large structures (>512 residues) benefit from CUDA and `iterate=true`.
- **Missing Chain or Assets:** Ensure `MERIZO_DATA` points to the directory containing `predict.py` and `weights/weights_part_*.pt`, and specify a `chain` present in the first PDB model.
- **PDB Input:** Merizo requires backbone `N`, `CA`, `C`, and `O` atoms in PDB format.

## Sources & Citation

**Source**:
- https://github.com/psipred/merizo
- https://doi.org/10.1038/s41467-023-43934-4

**License**: GPL-3.0

**Citation**:
```bibtex
@article{lau2023merizo,
  title = {Merizo: a rapid and accurate protein domain segmentation method using invariant point attention},
  author = {Lau, Andy M. and Kandathil, Shaun M. and Jones, David T.},
  journal = {Nature Communications},
  year = {2023},
  volume = {14},
  pages = {8445},
  doi = {10.1038/s41467-023-43934-4}
}
```
