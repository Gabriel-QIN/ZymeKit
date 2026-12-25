# EZSpecificity

![EZSpecificity Banner](assets/banner.jpg)

**EZSpecificity** is a structure-and-sequence deep-learning model for predicting pairwise enzyme–substrate specificity by explicitly reasoning over the 3D active-site pocket around a docked substrate. By integrating equivariant geometric learning with pretrained protein and molecular representations, it addresses fine-grained specificity discrimination where sequence-only models lose active-site context.

EZSpecificity models each docked enzyme–substrate pocket as a 3D geometric graph processed by a 3-layer equivariant graph neural network (`egnn`, hidden dimension 128) that updates node features $\mathbf{h}_i^{(l)}$ and coordinates $\mathbf{x}_i^{(l)}$ using relative squared distances $d_{ij}^2 = \|\mathbf{x}_i^{(l)} - \mathbf{x}_j^{(l)}\|_2^2$, preserving rotational and translational invariance. Precomputed ESM residue embeddings and GROVER atom/fingerprint molecular representations are aligned with pocket geometry through multi-head cross-attention before producing a specificity logit $z$ and activity probability:

$$
P(\text{active}) = \sigma(z) = \frac{1}{1 + e^{-z}}
$$

In enzyme discovery and engineering, EZSpecificity is used to distinguish closely related enzyme variants or regioisomeric substrates using prepared docked complex features and to compare alternative substrate binding poses within an active site.

**In ZymeKit:** This wrapper runs pretrained EZSpecificity `structure_sequence` inference (`operation="predict"`) over author-prepared docked structure, ESM, and GROVER LMDB feature stores specified by `prepared_config` (or `"bundled"` for the bundled fixture). It also supports offline auditing of exported EZSpecificity logit reports for repeated indices (`operation="inspect_report"`).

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

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run ezspecificity --example
python zymekit.py run ezspecificity --file tools/enzyme_properties/substrate_specificity/ezspecificity/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/substrate_specificity/ezspecificity
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/antecede/EZSpecificity

**Citation**:
```bibtex
@misc{ezspecificity,
  title = {{EZSpecificity}},
  howpublished = {\url{https://github.com/antecede/EZSpecificity}}
}
```
