# Chainsaw

![Chainsaw Banner](assets/banner.jpg)

**Chainsaw** is a supervised deep-learning method for 3D protein domain segmentation that predicts structural domain boundaries and discontinuous domain assignments from experimental PDB or AlphaFold mmCIF structures.

Chainsaw represents a protein chain as a 2D pairwise $C_\alpha$ distance matrix stacked with STRIDE-derived secondary-structure helix and strand channels, passes these channels through a residual convolutional network (`trRosettaNetwork`) to predict pairwise residue co-membership probabilities $P_{ij} \in [0, 1]$, and partitions the graph via sparse low-rank assignment (`SparseLowRank`) followed by secondary-structure boundary refinement:

$$\hat{A} = \sigma\!\left(f_\theta(D, H, E)\right) \in [0, 1]^{L \times L}, \qquad c = \text{confidence}(\hat{A}, \mathcal{D}).$$

In enzyme discovery and protein engineering, Chainsaw decomposes multidomain enzymes and AlphaFold predictions into compact globular domains, aiding domain-boundary engineering, structural homology search, and functional annotation across large proteome datasets.

**In ZymeKit:** This wrapper runs local Chainsaw (`model_v3`) domain segmentation on CPU or CUDA from a `.pdb` or `.cif` file (`pdb_path`) or inline structure text (`pdb_text`), returning predicted domain count (`ndom`), domain boundary ranges (`chopping`), confidence score (`confidence`), `residue_ranges`, and per-domain lengths.

## Installation & Model Weights

Point `CHAINSAW_DATA` to a local checkout of [JudeWells/chainsaw](https://github.com/JudeWells/chainsaw) containing `get_predictions.py`, `saved_models/model_v3/`, and the compiled `stride/stride` binary (or set `STRIDE_EXE`). Run from this toolkit directory:

```bash
export CHAINSAW_DATA="/path/to/Chainsaw"
PYTHON_BIN=python bash install.sh --check
python example.py
```

For a fresh Conda environment, set `HTTPS_PROXY` if needed and run `bash install.sh` to install [requirements.txt](requirements.txt) into `$TOOL_PREFIX` or `$HOME/.conda/envs/enzyme-chainsaw`. Weights and STRIDE are never downloaded at runtime by the wrapper.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify chainsaw
python zymekit.py run chainsaw --example
python zymekit.py run chainsaw --file tools/structure_analysis/domain_segmentation/chainsaw/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

```bash
cd tools/structure_analysis/domain_segmentation/chainsaw
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string \| null` | Conditional | `null` | Path to a local `.pdb` or `.cif` file; provide exactly one of `pdb_path` or `pdb_text`. |
| `pdb_text` | `string \| null` | Conditional | `null` | Inline PDB or mmCIF coordinate text; provide exactly one of `pdb_path` or `pdb_text`. |
| `structure_format` | `string` | No | `'auto'` | Format hint (`'auto'`, `'pdb'`, or `'cif'`) when supplying `pdb_text`. |
| `chain` | `string \| null` | No | `null` | Target chain ID; when `null`, selects the first chain in the structure. |
| `min_domain_length` | `integer` | No | `30` | Minimum residue count retained per domain during post-processing. |
| `min_ss_components` | `integer` | No | `2` | Minimum secondary-structure elements required per domain. |
| `remove_disordered_domain_threshold` | `number` | No | `0.35` | Minimum secondary-structure residue fraction required to keep a domain. |
| `post_process_domains` | `boolean` | No | `true` | Apply secondary-structure trimming and minimum domain filtering. |
| `device` | `string` | No | `'cpu'` | Execution device (`'cpu'`, `'cuda'`, or `'auto'`). |

| Output Field | Type | Description |
|---|---|---|
| `operation` | `string` | Fixed operation identifier (`'segment'`). |
| `model` | `string` | Model identifier (`'Chainsaw-v3'`). |
| `inference_executed` | `boolean` | Always `true` when segmentation completes. |
| `device` | `string` | Resolved execution device (`'cpu'` or `'cuda'`). |
| `chain` | `string` | Target chain identifier processed. |
| `sequence_md5` | `string` | MD5 digest of the scorable chain sequence. |
| `nres` | `integer` | Total scorable residues in the selected chain. |
| `ndom` | `integer` | Predicted domain count. |
| `chopping` | `string \| null` | Domain residue ranges (`,` between domains, `_` between discontinuous segments). |
| `confidence` | `number` | Global Chainsaw domain assignment confidence score in `[0, 1]`. |
| `residue_ranges` | `array<string>` | Ordered list of per-domain residue range strings. |
| `domains` | `array<object>` | Per-domain `domain_id`, `range`, `segments`, and `length`. |

## Limitations & Troubleshooting

- **Backbone & STRIDE Requirements:** Chainsaw requires finite `N`, `CA`, `C`, and `O` coordinates for every standard residue in the target chain, and a working `stride` executable (`CHAINSAW_DATA/stride/stride`, `STRIDE_EXE`, or `PATH`).
- **Residue Labeling:** Predicted ranges map back to the PDB/mmCIF residue numbers (`res_label`) of the selected chain.

## Sources & Citation

**Source**:
- https://github.com/JudeWells/chainsaw
- https://doi.org/10.1093/bioinformatics/btae296

**License**: MIT

**Citation**:
```bibtex
@article{wells2024chainsaw,
  title = {Chainsaw: protein domain segmentation with fully convolutional neural networks},
  author = {Wells, Jude and Hawkins-Hooker, Alex and Bordin, Nicola and Paige, Brooks and Orengo, Christine},
  journal = {Bioinformatics},
  year = {2024},
  volume = {40},
  number = {5},
  pages = {btae296},
  doi = {10.1093/bioinformatics/btae296}
}
```
