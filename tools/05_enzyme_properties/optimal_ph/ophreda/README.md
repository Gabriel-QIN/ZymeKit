# OpHReda

![OpHReda Banner](assets/banner.jpg)

**OpHReda** is a retrieval-augmented deep-learning model for predicting continuous enzyme optimal pH directly from a single protein sequence. By pairing a compact protein language model with explicit nearest-neighbor retrieval against a large training embedding database, it provides both the predicted optimum pH and neighbor similarity metadata for out-of-distribution awareness.

OpHReda encodes each sequence with `esm2_t30_150M_UR50D` (padded or truncated to 1,000 tokens) and processes local sequence motifs through multi-scale convolutional layers. Simultaneously, it queries a 95,871-row training embedding database to retrieve the top-$k$ ($k = 3$) neighbors maximizing cosine similarity with query embedding $\mathbf{q}$, then fuses retrieved pH class frequencies with learned logits in a Transformer calibrator to produce $\widehat{\mathrm{pH}}_{\text{opt}}$:

$$
s(\mathbf{q}, \mathbf{d}_j) = \frac{\mathbf{q}^{\top} \mathbf{d}_j}{\|\mathbf{q}\|_2 \|\mathbf{d}_j\|_2}
$$

In enzyme discovery and engineering, OpHReda is used to predict continuous optimal pH with transparent retrieval neighbor indices, assess similarity to experimentally characterized training homologs during enzyme mining, and flag out-of-distribution sequences.

**In ZymeKit:** This wrapper runs pretrained OpHReda inference (`operation="predict"`) on a single protein sequence using ESM-2 150M embeddings, top-3 cosine database retrieval, and the Transformer calibrator. It also supports offline auditing of archived OpHReda JSON retrieval reports (`operation="inspect_report"`).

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

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run ophreda --example
python zymekit.py run ophreda --file tools/enzyme_properties/optimal_ph/ophreda/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/optimal_ph/ophreda
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/RIA-lab/OpHReda

**License**: MIT

**Citation**:
```bibtex
@misc{ophreda,
  title = {{OpHReda}: Advancing enzyme optimal pH prediction via retrieved embedding data augmentation},
  howpublished = {\url{https://github.com/RIA-lab/OpHReda}}
}
```
