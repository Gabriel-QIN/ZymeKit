# TM-Vec

Predict pairwise TM-scores directly from protein sequences using protein language model embeddings.

## What It Does

**TM-Vec** is a deep-learning method for predicting pairwise structural similarity (TM-score) directly from primary amino-acid sequences—without requiring 3D structure prediction or geometric alignment. By embedding sequences into a metric space trained to mirror true structural distances, it enables rapid remote-homology discovery and large-scale pre-filtering of unmodeled enzyme candidates at orders of magnitude higher throughput than 3D aligners.

**Supported operations in ZymeKit:**
- Accepts protein sequences in FASTA format and returns predicted pairwise TM-scores or nearest structural neighbors.

**Scientific use cases:**
- Detecting remote structural homology directly from sequence before running 3D folding.
- Fast pre-filtering of large metagenomic enzyme libraries prior to Foldseek, Dali, or TM-align verification.
- Annotating unmodeled or low-sequence-identity proteins against structurally characterized families.

## How It Works

TM-Vec encodes each amino-acid sequence using the pretrained ProtT5 protein language model and projects its representations through a neural pooling head trained with pairs of structures and their ground-truth TM-scores. Because the resulting fixed-size vectors $\mathbf{z}$ are learned so that their cosine similarity approximates the true pairwise TM-score, comparing two proteins reduces to a single fast vector dot product. This enables near-instant all-against-all structural triage across large sequence collections.

$$\widehat{\text{TM}}(q, t) = \frac{\mathbf{z}_q^\top \mathbf{z}_t}{\|\mathbf{z}_q\|_2 \|\mathbf{z}_t\|_2}$$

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
```python
# 1. Unified Python API (from repo root)
from zymekit import call
result = call("tmvec", **request)
```

```bash
# 2. Unified CLI (from repo root)
python zymekit.py call tmvec --input tools/structure_analysis/structure_search_and_alignment/tmvec/examples/request.json

# 3. Standalone api.py (from this tool directory)
python api.py < examples/request.json

# 4. Interactive notebook
jupyter notebook example.ipynb
```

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/tymor22/tm-vec
- https://huggingface.co/scikit-bio/tmvec
- https://huggingface.co/Rostlab/prot_t5_xl_uniref50
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://github.com/tymor22/tm-vec
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{tmvec,
  title = {TM-Vec},
  howpublished = {\url{https://github.com/tymor22/tm-vec}}
}
```
