# OpHReda

## What It Does

**OpHReda** is a retrieval-augmented deep-learning model for predicting continuous enzyme optimal pH directly from a single protein sequence. Its distinguishing strength is pairing a compact protein language model with explicit nearest-neighbor retrieval against a large training embedding database, returning both the predicted optimum pH and the similarity of the closest known neighbors so users can judge out-of-distribution risk during enzyme mining.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs pretrained OpHReda inference with ESM-2 150M embeddings, top-3 cosine database retrieval, and the Transformer calibrator.
- `operation="inspect_report"`: audits archived OpHReda JSON retrieval reports.

**Scientific use cases:**
- Predicting continuous enzyme optimal pH with transparent retrieval neighbor indices.
- Inspecting similarity to the training embedding database for out-of-distribution awareness.
- Auditing archived OpHReda JSON exports via `operation="inspect_report"`.

## How It Works

OpHReda encodes each input sequence with `esm2_t30_150M_UR50D` (padded or truncated to 1,000 tokens) and processes the representation through multi-scale convolutional layers to capture local sequence motifs. Simultaneously, it queries a 95,871-row training embedding database to retrieve the top-3 nearest neighbors by cosine similarity. Fusing the retrieved pH class frequencies with the learned sequence logits through a Transformer calibrator anchors predictions in experimentally characterized homologs while remaining responsive to sequence variation.

Given query embedding $\mathbf{q}$ from `esm2_t30_150M_UR50D`, OpHReda retrieves the top-$k$ ($k=3$) database neighbors maximizing cosine similarity:

$$
s(\mathbf{q}, \mathbf{d}_j) = \frac{\mathbf{q}^{\top} \mathbf{d}_j}{\|\mathbf{q}\|_2 \|\mathbf{d}_j\|_2}
$$

Retrieved class frequencies are fused with learned logits and refined by a Transformer calibrator to produce $\widehat{\mathrm{pH}}_{\text{opt}}$.

**Original repository:** [https://github.com/RIA-lab/OpHReda](https://github.com/RIA-lab/OpHReda)

![OpHReda architecture overview](assets/architecture.png)

## Installation & Model Weights

Install the dependencies in [requirements.txt](requirements.txt) and set `OPHREDA_DATA` to the OpHReda deployment directory containing `ophreda_predict.py`, `plm/`, `pretrained/`, and `retrieval/`.

```bash
chmod +x install.sh
OPHREDA_DATA=/path/to/OpHReda PYTHON_BIN=python3 bash install.sh --check
```

Set `OPHREDA_DATA` to a directory containing:

- `ophreda_predict.py` and `model/models/ophreda.py`
- `plm/esm2_t30_150M_UR50D/`
- `pretrained/model.safetensors`
- `retrieval/database.pt`

The predictor instance is cached in-process keyed by `(root, device)`.

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/OpHReda`

## Quickstart

Run `ophreda` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/optimal_ph/ophreda/examples/request.json").read_text()) if Path("tools/enzyme_properties/optimal_ph/ophreda/examples/request.json").exists() else {}
result = zymekit.run("ophreda", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run ophreda --input tools/enzyme_properties/optimal_ph/ophreda/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run OpHReda model inference ('predict') or inspect an existing JSON export ('inspect_report'). |
| `sequence` | `string` | No | — | Single protein amino-acid sequence (truncated to 998 residues + BOS/EOS for ESM-2 150M). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for OpHReda inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON export containing a predictions map with retrieval_neighbors. |
| `require_order` | `boolean` | No | `true` | For operation='inspect_report': fail if neighbor ranks are non-sequential or cosine similarities increase. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

Runs on CPU (~3.3 GiB peak RSS) or CUDA GPU with PyTorch cosine matrix retrieval.

- Tokenization uses a fixed `max_length=1000` (sequences longer than 998 residues are truncated and flagged).
- Retrieval database rows do not ship with accession ID mappings, so neighbors are reported by database index and pH class.

- Verify `OPHREDA_DATA` includes `plm/esm2_t30_150M_UR50D/model.safetensors`, `retrieval/database.pt`, and `pretrained/model.safetensors`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/RIA-lab/OpHReda
- https://github.com/RIA-lab/OpHReda/tree/66715f87815e5640217f1d647e3734f181467e32
- https://github.com/RIA-lab/OpHReda/blob/66715f87815e5640217f1d647e3734f181467e32/README.md
- https://github.com/RIA-lab/OpHReda/blob/66715f87815e5640217f1d647e3734f181467e32/LICENSE
- https://github.com/RIA-lab/OpHReda/blob/66715f87815e5640217f1d647e3734f181467e32/architecture.png
documentation_images:
- source: https://github.com/RIA-lab/OpHReda/blob/66715f87815e5640217f1d647e3734f181467e32/architecture.png
  file: assets/architecture.png
  sha256: 777e68d1c267e35bc49454ae63f6ebb379dd28442cf4d709cfad9c8c4ee84e59
```

### License

```yaml
data: unverified
redistribution: The MIT License carries a 2025 copyright notice for Ziqi Zhang. Retain the copyright and permission notices with copies. Review
  external model files, data, illustrations and third-party components separately.
reference: https://github.com/RIA-lab/OpHReda/blob/66715f87815e5640217f1d647e3734f181467e32/LICENSE
software: MIT
weights: unverified
artwork: Unmodified project documentation from the pinned MIT repository. Keep assets/LICENSE.txt with copies. 
  SHA-256 of each file.
```

### Citation

```bibtex
@misc{ophreda,
  title = {{OpHReda}},
  howpublished = {\url{https://github.com/RIA-lab/OpHReda/tree/66715f87815e5640217f1d647e3734f181467e32}},
  note = {Software repository RIA-lab/OpHReda, revision 66715f87815e5640217f1d647e3734f181467e32}
}
```
