# FusionESP

## What It Does

**FusionESP** (FusionESP-1280) is a contrastive multimodal framework that predicts enzyme–substrate compatibility by projecting protein sequences and small-molecule substrates into a shared embedding space. Because compatibility is evaluated via cosine similarity on the unit hypersphere, it is fast and scalable for all-against-all virtual screening of candidate substrates against enzyme libraries without requiring 3D structures or docking.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): computes ESM-2 650M and MoLFormer-XL-both-10pct embeddings, projects them through the contrastive head, and returns cosine similarity and binary interaction decisions.
- `operation="inspect_report"`: validates threshold and label consistency in archived FusionESP JSON exports.

**Scientific use cases:**
- Scoring enzyme–substrate pairs directly from protein sequence and SMILES strings.
- Screening candidate substrate panels against a target enzyme sequence.
- Validating threshold/label consistency in archived FusionESP exports.

## How It Works

FusionESP-1280 encodes each enzyme sequence using mean-pooled layer-33 representations from `esm2_t33_650M_UR50D` (1,280 dimensions) and encodes each RDKit-canonicalized substrate SMILES using the pooler output of `MoLFormer-XL-both-10pct` (768 dimensions). A contrastive projection head with a shared 128-dimensional BatchNorm layer maps both modalities onto the unit hypersphere so compatible enzyme–substrate pairs align closely. Compatibility is scored by cosine similarity and thresholded at the published cutoff of `0.5` to produce a binary interaction call.

Both projected embeddings $\mathbf{u}$ (ESM-2 protein) and $\mathbf{v}$ (MoLFormer-XL substrate) are $\ell_2$-normalized onto the unit hypersphere. Compatibility is measured by cosine similarity and compared against the threshold $\tau = 0.5$:

$$
s(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u}^{\top} \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2}, \qquad
\hat{y} = \mathbb{I}\!\left[s(\mathbf{u}, \mathbf{v}) \ge 0.5\right]
$$

**Original repository:** [https://github.com/dzjxzyd/FusionESP_server_1280](https://github.com/dzjxzyd/FusionESP_server_1280)

![FusionESP-1280 architecture overview](https://github.com/dzjxzyd/FusionESP_server_1280/blob/9507453b0a72ff5d76156686b3eade81a067feda/static/css/Whole%20architecture.png?raw=true)

## Installation & Model Weights

Run `bash install.sh --check` with `PYTHON_BIN` pointing to a Python 3.10+ environment containing `torch`, `fair-esm`, `transformers`, `safetensors`, and `rdkit`, and `FUSIONESP_DATA` pointing to the `FusionESP` asset directory.

```bash
export FUSIONESP_DATA=/path/to/FusionESP
PYTHON_BIN=/path/to/python bash install.sh --check
python example.py
```

Set `FUSIONESP_DATA` to a directory containing:

- `verification/source/best_model.api.pt`
- `MoLFormer-XL-both-10pct/` (`config.json`, `tokenizer_config.json`, `vocab.json`, `modeling_molformer.py`, `configuration_molformer.py`, `tokenization_molformer.py`, `model.safetensors`)

The ESM-2 650M checkpoint (`esm2_t33_650M_UR50D.pt`) is located via `FUSIONESP_ESM`, inside `FUSIONESP_DATA`, or in a sibling `shared-esm/` directory. Required Python packages are listed in [requirements.txt](requirements.txt).

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/zymeforge/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/extended/FusionESP`

## Quickstart

Run `fusionesp` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/substrate_specificity/fusionesp/examples/request.json").read_text()) if Path("tools/enzyme_properties/substrate_specificity/fusionesp/examples/request.json").exists() else {}
result = zymekit.run("fusionesp", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run fusionesp --input tools/enzyme_properties/substrate_specificity/fusionesp/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained FusionESP-1280 inference ('predict') or audit an exported report ('inspect_report'). |
| `sequence` | `string` | No | — | Protein amino-acid sequence (1-5,499 residues). |
| `substrate` | `string` | No | — | Substrate SMILES string (canonicalized with RDKit before MoLFormer tokenization). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for FusionESP inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON export with model 'FusionESP-1280' and score_type 'cosine_similarity'. |
| `tie_policy` | `strict` \| `inclusive` | No | `"strict"` | For operation='inspect_report': strict (> threshold) or inclusive (>= threshold) tie handling. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

CPU inference works on standard Linux x86-64 hosts with sufficient RAM for ESM-2 650M (2.6 GB) and MoLFormer-XL (187 MB). A CUDA GPU accelerates encoding.

Protein sequences must be shorter than 5,500 residues. Substrates must be valid RDKit SMILES that fit within MoLFormer's maximum position embeddings.

Ensure `FUSIONESP_DATA` contains `verification/source/best_model.api.pt` and the complete `MoLFormer-XL-both-10pct/` directory. All Hugging Face loads use `local_files_only=True` and never make network requests. On Linux systems where system `libstdc++.so.6` is older than the Conda environment's RDKit build, `api.py` automatically preloads `lib/libstdc++.so.6`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/dzjxzyd/FusionESP_server_1280
- https://github.com/dzjxzyd/FusionESP_server_1280/tree/9507453b0a72ff5d76156686b3eade81a067feda
- https://github.com/dzjxzyd/FusionESP_server_1280/blob/9507453b0a72ff5d76156686b3eade81a067feda/README.md
- https://github.com/dzjxzyd/FusionESP_server_1280/blob/9507453b0a72ff5d76156686b3eade81a067feda/static/css/Whole%20architecture.png
- https://github.com/dzjxzyd/FusionESP_server_1280/blob/9507453b0a72ff5d76156686b3eade81a067feda/static/css/Whole%20architecture.jpg
```

### License

```yaml
data: unverified
redistribution: The reviewed tree contains no top-level license, and the README gives
  no explicit redistribution permission. Verify rights for the server code, architecture
  figures, model files, external data and dependencies before sharing them.
reference: https://github.com/dzjxzyd/FusionESP_server_1280/tree/9507453b0a72ff5d76156686b3eade81a067feda
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{fusionesp,
  title = {{FusionESP}},
  howpublished = {\url{https://github.com/dzjxzyd/FusionESP_server_1280/tree/9507453b0a72ff5d76156686b3eade81a067feda}},
  note = {Software repository dzjxzyd/FusionESP\_server\_1280, revision 9507453b0a72ff5d76156686b3eade81a067feda}
}
```
