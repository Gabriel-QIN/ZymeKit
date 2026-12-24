# EZSpecificity

## What It Does

**EZSpecificity** is a structure-and-sequence deep-learning model for predicting pairwise enzyme–substrate specificity by explicitly modeling the 3D active-site pocket around a docked substrate. By combining equivariant geometric reasoning with pretrained protein and molecular representations, it excels at fine-grained discrimination between closely related enzyme variants or regioisomeric substrates when precomputed docking and feature stores are available.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs pretrained EZSpecificity `structure_sequence` inference (3-layer EGNN + cross-attention) on author-prepared docked structure, ESM, and GROVER LMDB feature stores referenced by `prepared_config` (or `"bundled"` for the bundled example).
- `operation="inspect_report"`: audits exported EZSpecificity logit reports for repeated indices.

**Scientific use cases:**
- Scoring enzyme–substrate pairs from prepared docked complex feature sets.
- Comparing alternative docking poses for the same enzyme–substrate pair.
- Auditing archived EZSpecificity logit exports for repeated indices.

## How It Works

EZSpecificity encodes each docked enzyme–substrate pocket as a 3D geometric graph processed by a 3-layer equivariant graph neural network (`egnn`, hidden dimension 128), ensuring predictions remain invariant to global rotation and translation of the complex. In parallel, it ingests pretrained ESM residue embeddings and GROVER atom/fingerprint molecular representations, aligning pocket geometry with evolutionary and chemical context through multi-head cross-attention. Because inference requires precomputed pocket, ESM, and GROVER LMDB stores, requests supply a `prepared_config` YAML (or `"bundled"` to run the verification fixture).

The 3-layer equivariant GNN (`egnn`) updates node features $\mathbf{h}_i^{(l)}$ and 3D coordinates $\mathbf{x}_i^{(l)}$ using relative squared distances $d_{ij}^2 = \|\mathbf{x}_i^{(l)} - \mathbf{x}_j^{(l)}\|_2^2$, followed by cross-attention pooling and a sigmoid probability head:

$$
P(\text{active}) = \sigma(z) = \frac{1}{1 + e^{-z}}
$$

**Original repository:** [https://github.com/antecede/EZSpecificity](https://github.com/antecede/EZSpecificity)

## Installation & Model Weights

Run `bash install.sh --check` with `PYTHON_BIN` pointing to a Python 3.10+ environment containing `torch`, `torch_geometric`, `lmdb`, `easydict`, `pyyaml`, and `pandas`, and `EZSPECIFICITY_DATA` pointing to the EZSpecificity (`ESP`) asset directory.

```bash
export EZSPECIFICITY_DATA=/path/to/ESP
PYTHON_BIN=/path/to/python bash install.sh --check
python example.py
```

Set `EZSPECIFICITY_DATA` to a directory containing:

- `saved_model/model/run_0/models/best-checkpoint.ckpt`
- `verification/compat-src/` (`Models/ss.py`, `Datasets/brenda.py`, and supporting modules)
- `verification/prepared.yml` and its referenced LMDB/structure assets (for `prepared_config="bundled"`)

Required Python packages are listed in [requirements.txt](requirements.txt).

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/runtime-env/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/extended/ESP`

## Quickstart

Run `ezspecificity` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/substrate_specificity/ezspecificity/examples/request.json").read_text()) if Path("tools/enzyme_properties/substrate_specificity/ezspecificity/examples/request.json").exists() else {}
result = zymekit.run("ezspecificity", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run ezspecificity --input tools/enzyme_properties/substrate_specificity/ezspecificity/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained EZSpecificity inference ('predict') or audit an exported report ('inspect_report'). |
| `prepared_config` | `string \| null` | No | `null` | Path to a YAML config referencing author-prepared docked structures, ESM, and GROVER LMDB features, or 'bundled'/null to run the bundled verification example under EZSPECIFICITY_DATA. |
| `batch_size` | `integer` | No | `1` | Inference batch size (1-16). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for EZSpecificity inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON export with model 'EZSpecificity' and score_type 'logit'. |
| `distinguish_docks` | `boolean` | No | `true` | For operation='inspect_report': include Dock Index when counting duplicate records. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

CPU inference works on standard Linux x86-64 hosts with minimal memory (checkpoint is 22 MB). A CUDA GPU accelerates larger batches.

Raw amino-acid sequence and SMILES strings alone are insufficient for EZSpecificity inference. A complete feature pipeline (docked complex pocket structures, ESM embeddings, and GROVER features) must be prepared beforehand and referenced via `prepared_config`.

Ensure `EZSPECIFICITY_DATA` points to the directory containing `saved_model/model/run_0/models/best-checkpoint.ckpt` and `verification/compat-src/Models/ss.py`, and that `lmdb` is installed in the selected Python environment.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/antecede/EZSpecificity
- https://github.com/antecede/EZSpecificity/tree/88279eac84ac39e478b31b7b01e1f99f6d0f41bf
- https://github.com/antecede/EZSpecificity/blob/88279eac84ac39e478b31b7b01e1f99f6d0f41bf/readme.md
- https://github.com/antecede/EZSpecificity/blob/88279eac84ac39e478b31b7b01e1f99f6d0f41bf/other_softwares/grover_software/LICENSE
```

### License

```yaml
data: unverified
redistribution: The reviewed revision contains no root license or explicit project-wide
  grant in its README. The nested GROVER license applies to that component under its
  own terms. Obtain confirmation from the relevant rights holders before redistributing
  the parent software, weights or data.
reference: https://github.com/antecede/EZSpecificity/tree/88279eac84ac39e478b31b7b01e1f99f6d0f41bf
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{ezspecificity,
  title = {{EZSpecificity}},
  howpublished = {\url{https://github.com/antecede/EZSpecificity/tree/88279eac84ac39e478b31b7b01e1f99f6d0f41bf}},
  note = {Software repository antecede/EZSpecificity, revision 88279eac84ac39e478b31b7b01e1f99f6d0f41bf}
}
```
