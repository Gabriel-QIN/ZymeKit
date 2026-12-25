# TM-Vec

![TM-Vec Banner](assets/banner.jpg)

**TM-Vec** is a deep-learning method for predicting pairwise structural similarity (TM-score) directly from primary amino acid sequences without requiring 3D structure prediction or geometric alignment. By embedding sequences into a metric space trained to mirror true structural distances, it enables fast remote-homology triage for unmodeled proteins at high throughput.

TM-Vec encodes each amino acid sequence with the pretrained ProtT5 protein language model and projects residue representations through a neural pooling head trained on pairs of protein structures with ground-truth TM-scores. Because the resulting fixed-size vectors $\mathbf{z}_q, \mathbf{z}_t$ are trained so their cosine similarity approximates the pairwise TM-score, comparing two proteins reduces to a fast vector dot product:

$$\widehat{\text{TM}}(q, t) = \frac{\mathbf{z}_q^\top \mathbf{z}_t}{\|\mathbf{z}_q\|_2 \|\mathbf{z}_t\|_2}$$

In enzyme discovery and engineering, TM-Vec is used to detect remote structural homology directly from sequence before running 3D structure prediction, pre-filter large metagenomic enzyme libraries prior to Foldseek, DALI, or TM-align confirmation, and group low-identity enzyme candidates by predicted fold similarity.

**In ZymeKit:** This wrapper computes TM-Vec embedding cosine similarity (`cosine`) and `cosine_distance` between two supplied amino acid sequences (`sequence_a` and `sequence_b`, 1–511 residues each, with `batch_size` 1 or 2 on `cpu`, `cuda`, or `auto`), returning `lengths`, `batch_size`, `cosine`, `cosine_distance`, and `device` without performing database search.

## Installation & Model Weights
With `TOOL_PREFIX` set, both `bash install.sh` and `bash install.sh --check` use Python from that prefix. Relative prefixes resolve from the calling directory. Existing prefixes are checked without package downloads. Use a new prefix for installation if dependencies are missing. Without a prefix, `--check` uses `PYTHON_BIN`.

On Linux x86-64, set `TMVEC_DATA` to a local directory containing the two model folders described below. With a compatible Python environment, run from this directory.

```bash
export TMVEC_DATA="/path/to/models"
PYTHON_BIN=python bash install.sh --check
python example.py
```

For a separate Conda prefix, set HTTPS_PROXY for package downloads and run `bash install.sh`. Activate `$HOME/.conda/envs/enzyme-tmvec` or your TOOL_PREFIX. The installer does not fetch model data.

Use existing directories or local symbolic links below `TMVEC_DATA` (default `data/` next to the API).

| Directory | Required files | Tested weight SHA-256 |
|---|---|---|
| scikit-bio--tmvec | config.json and model.safetensors | `3dfb23e90777983d3b7a6bbfe857971e825178d499608b6b97f2508fbdec9536` |
| Rostlab--prot_t5_xl_uniref50 | config.json, pytorch_model.bin, spiece.model, tokenizer_config.json and special_tokens_map.json | `c06141d42e93c12b5f6d95c701952156bd4079661f5f2d981d0d2036ba96dae9` |

The process caches one checkpoint pair by resolved directory and device. Switching devices replaces the cached pair. Restart after replacing a file in place.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run tmvec --example
python zymekit.py run tmvec --file tools/structure_analysis/structure_search_and_alignment/tmvec/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/structure_analysis/structure_search_and_alignment/tmvec
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| — | — | — | — | See `schema.json` |

| Output Field | Type | Description |
|---|---|---|
| `result` | object | Tool-specific result payload; see `schema.json` |

## Limitations & Troubleshooting
The CPU checks used Python 3.11.17, PyTorch 2.11.0, Transformers 4.57.6 and SentencePiece 0.2.2. The large ProtT5 checkpoint requires approximately 11 GB of disk space when stored once. Peak RAM is unknown.

The bundled pair was also checked using the ProtT5-XL encoder and TM-Vec projection on an NVIDIA A100 80 GB PCIe using PyTorch 2.11.0 with CUDA 12.8. The CPU and CUDA cosines agreed within an absolute tolerance of `1e-5`. To repeat the [device check](test_api.py), run `python -c "from test_api import test_pair_device; test_pair_device()"` in this directory. On a CPU-only host it checks automatic CPU selection and explicit CUDA rejection.

No database search, hit ranking, alignment, mutation generation or variant scoring. No index or manifest is provided. The numerical comparison was checked against the available local implementation.

Check both directory names and the tokenizer files when the encoder cannot load. Use the complete XL-UniRef50 checkpoint. A TM-Vec head alone is insufficient.

## Sources & Citation

**Source**:
- https://github.com/tymor22/tm-vec
- https://huggingface.co/scikit-bio/tmvec
- https://huggingface.co/Rostlab/prot_t5_xl_uniref50

**Citation**:
```bibtex
@misc{tmvec,
  title = {TM-Vec},
  howpublished = {\url{https://github.com/tymor22/tm-vec}}
}
```
