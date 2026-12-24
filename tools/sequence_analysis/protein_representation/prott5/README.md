# ProtT5-XL-UniRef50

![ProtT5 Banner](assets/banner.jpg)

Compute a whole-record ProtT5-XL-UniRef50 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. Original repository: <https://github.com/agemagician/ProtTrans>.

## What It Does

ProtT5-XL is a T5 encoder-decoder protein language model from the ProtTrans project pretrained on BFD and UniRef50, known for producing strong per-residue and global sequence embeddings for secondary-structure, localization, and enzyme-function prediction. Unlike BERT-style models, its tokenizer operates on space-separated uppercase amino acids and maps rare residues (`U`, `Z`, `O`, `B`) to `X`.

This toolkit extracts pooled ProtT5 encoder embeddings (`task="embedding"`), compares two sequences (`task="similarity"`) while counting rare-residue normalizations, and provides lightweight `tokenize`, `differences`, and `alignment_summary` utilities.

**Scientific use cases:**

Generate global protein representations using a T5 encoder backbone, measure pairwise embedding similarity between enzyme variants, or verify how rare amino acid symbols are normalized prior to inference.

- **Inputs:** `sequence_a`, `sequence_b`, `rare_residues`, `task`, `device`.

## How It Works

The ProtT5 encoder processes space-separated amino acid tokens without invoking the decoder. After excluding padding and the end-of-sequence token, per-residue hidden states from the final encoder layer are mean-pooled into a single fixed-length vector.

### Mathematical formulation

ProtT5-XL uses a T5 encoder trained with span-corruption / masked token denoising on UniRef50 sequences $x = (x_1, \dots, x_L)$:

$$\mathcal{L}_{\text{T5}}(\theta) = -\sum_{t \in \mathcal{M}} \log p_\theta\!\left(x_t \mid x_{\setminus \mathcal{M}}\right).$$

Mean-pooling the encoder token representations $h_i \in \mathbb{R}^{1024}$ produces a global protein vector suitable for cosine-similarity retrieval and downstream prediction:

$$\bar{h}(x) = \frac{1}{L}\sum_{i=1}^{L} h_i, \qquad \mathrm{sim}(u, v) = \frac{\bar{h}(u)^\top \bar{h}(v)}{\lVert \bar{h}(u) \rVert_2 \,\lVert \bar{h}(v) \rVert_2}.$$

- **Original repository**: [agemagician/ProtTrans](https://github.com/agemagician/ProtTrans)

ProtT5-XL-UniRef50 is an encoder-decoder T5 Transformer pretrained on protein sequences. Per-residue encoder representations are mean-pooled to yield fixed-width 1024-dimensional protein embeddings.

## Installation & Model Weights

On Linux x86-64, point the tool at a trusted local copy of [Rostlab/prot_t5_xl_uniref50](https://huggingface.co/Rostlab/prot_t5_xl_uniref50). Use a separate directory for each checkpoint. Run from this toolkit directory.

```bash
export PROTT5_DATA="/path/to/prot_t5_xl_uniref50"
PYTHON_BIN=python bash install.sh --check
python example.py
```

The check runs the tests in the selected environment. For a new installation, set `HTTPS_PROXY` for package downloads and run `bash install.sh`. It installs [requirements.txt](requirements.txt) in the Conda prefix `$TOOL_PREFIX` or `$HOME/.conda/envs/enzyme-prott5`. Activate that prefix before using Python. Weights are never downloaded by the adapter.

All checks use `$TOOL_PREFIX/bin/python` when `TOOL_PREFIX` is set. Relative prefixes start in the calling directory. A missing interpreter fails the check even if `PYTHON_BIN` is available. Running `bash install.sh` reuses the selected prefix without a proxy when its pinned packages match. For offline setup, set `CONDA_OFFLINE=true` and point `PIP_FIND_LINKS` at a local wheel directory for any missing packages.

### Model Weights & Assets

This adapter uses SentencePiece 0.2.2 and the full XL-UniRef50 checkpoint. Keep `pytorch_model.bin`, `spiece.model`, `config.json`, `tokenizer_config.json` and `special_tokens_map.json` together. Allow space for an approximately 11 GB checkpoint.

The tested default weight file has SHA-256 `c06141d42e93c12b5f6d95c701952156bd4079661f5f2d981d0d2036ba96dae9`. Check its digest with `sha256sum`. The default directory is `data/` next to [api.py](api.py) when `PROTT5_DATA` is unset. The process caches one checkpoint by resolved directory and execution device. Switching devices replaces the cached model. Restart after replacing files in place.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("prott5", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run prott5 --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/protein_representation/prott5
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence_a` | `string` | Yes | `—` |  |
| `sequence_b` | `string | null` | No | `None` |  |
| `rare_residues` | `string` | No | `'map_to_x'` |  |
| `task` | `string` | No | `'similarity'` | Use one record for tokenize or embedding. Use two records for similarity or differences. Use alignment_summary for two rows of equal width. A gap is -. |
| `device` | `string` | No | `'cpu'` | Choose the encoder device for embedding or similarity. Leave cpu for all other tasks. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** The CPU checks used Python 3.11.17, PyTorch 2.11.0 and Transformers 4.57.6. Peak memory depends on the checkpoint and input lengths. No GPU is required.

The bundled pair was also checked with ProtT5-XL-UniRef50 on an NVIDIA A100 80 GB PCIe using PyTorch 2.11.0 with CUDA 12.8. The CPU and CUDA cosines agreed within an absolute tolerance of `1e-5`. To repeat the [device check](test_api.py), run `python -c "from test_api import test_pair_device; test_pair_device()"` in this directory. On a CPU-only host it checks automatic CPU selection and explicit CUDA rejection.

The local limit reserves one of 512 tokens for the end marker. The adapter does not silently truncate longer records. Pairwise tasks take two existing records. Differences are descriptive only. The tool does not generate variants, estimate their effects or search a database.

**Troubleshooting:**

Keep the supplied sequence unspaced. A mismatched SentencePiece file can change the number of encoded tokens. If loading fails, check the directory and the installed versions with `bash install.sh --check`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/agemagician/ProtTrans
- https://huggingface.co/Rostlab/prot_t5_xl_uniref50
```

### License

```yaml
software: Apache-2.0 (Transformers)
weights: unverified
data: No database required.
reference: https://huggingface.co/Rostlab/prot_t5_xl_uniref50
redistribution: Check original notices before sharing any weights.
```

### Citation

```bibtex
@misc{prott5,
  title = {ProtT5},
  howpublished = {\url{https://huggingface.co/Rostlab/prot_t5_xl_uniref50}}
}
```
