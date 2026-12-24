# SaProt

Compute a whole-record SaProt embedding or pair similarity. The differences task compares existing equal-length records without a model. Requires paired amino acid and 3Di letters. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with -- marking one gap. Original repository: <https://github.com/westlake-repl/SaProt>.

## What It Does

SaProt is a structure-aware protein language model trained with a joint vocabulary that pairs each amino acid letter with its Foldseek 3Di structural conformation token (441 combined tokens). Incorporating local 3D geometry directly into the token stream enables strong performance on structure-sensitive tasks such as mutation-effect, stability, and enzyme-function prediction.

This toolkit compares two residue/3Di token strings locally while reporting how many positions carry a known structural token, and also supports `embedding`, `tokenize`, `differences`, and `alignment_summary`.

**Scientific use cases:**

Audit structural-token coverage across residue/3Di inputs, extract pooled structure-aware embeddings, or compare two structurally encoded protein variants within the same SaProt checkpoint space.

- **Inputs:** `tokens_a`, `tokens_b`, `include_unknown`, `task`, `device`, `checkpoint`.

## How It Works

SaProt encodes paired amino-acid and 3Di tokens using a joint vocabulary, so the tokenizer preserves each residue–structure pair exactly. The encoder attends over the full sequence even when positions with unknown structural letters (`#`) are excluded from pooling.

### Mathematical formulation

SaProt pairs each residue token $r_i \in \mathcal{V}_{\text{AA}}$ with its Foldseek 3Di structural token $s_i \in \mathcal{V}_{\text{3Di}}$ into a joint structure-aware token $t_i = (r_i, s_i) \in \mathcal{V}_{\text{AA}} \times \mathcal{V}_{\text{3Di}}$, trained with masked language modeling:

$$\mathcal{L}_{\text{SaProt}}(\theta) = -\sum_{i \in \mathcal{M}} \log p_\theta\!\left(t_i \mid t_{\setminus \mathcal{M}}\right).$$

Mean-pooled embeddings $\bar{h}(t) = \frac{1}{L}\sum_{i=1}^{L} h_i$ capture both sequence identity and local 3D geometry; similarity between proteins is measured with cosine similarity $\mathrm{sim}(u, v) = \frac{\bar{h}(u)^\top \bar{h}(v)}{\lVert \bar{h}(u) \rVert_2 \,\lVert \bar{h}(v) \rVert_2}$.

- **Original repository**: [westlake-repl/SaProt](https://github.com/westlake-repl/SaProt)

SaProt is a structure-aware protein language model operating on a combined residue–3Di structural alphabet (Foldseek tokens). Its encoder embeds both sequence identity and local backbone geometry simultaneously.

## Installation & Model Weights

On Linux x86-64, point the tool at a trusted local copy of [westlake-repl/SaProt_35M_AF2](https://huggingface.co/westlake-repl/SaProt_35M_AF2). Use a separate directory for each checkpoint. Run from this toolkit directory.

```bash
export SAPROT_DATA="/path/to/SaProt_35M_AF2"
PYTHON_BIN=python bash install.sh --check
python example.py
```

The check runs the tests in the selected environment. For a new installation, set `HTTPS_PROXY` for package downloads and run `bash install.sh`. It installs [requirements.txt](requirements.txt) in the Conda prefix `$TOOL_PREFIX` or `$HOME/.conda/envs/enzyme-saprot`. Activate that prefix before using Python. Weights are never downloaded by the adapter.

All checks use `$TOOL_PREFIX/bin/python` when `TOOL_PREFIX` is set. Relative prefixes start in the calling directory. A missing interpreter fails the check even if `PYTHON_BIN` is available. Running `bash install.sh` reuses the selected prefix without a proxy when its pinned packages match. For offline setup, set `CONDA_OFFLINE=true` and point `PIP_FIND_LINKS` at a local wheel directory for any missing packages.

### Model Weights & Assets

Keep `pytorch_model.bin`, `config.json`, `vocab.txt`, `tokenizer_config.json` and `special_tokens_map.json` together. Both AF2 checkpoints (35M and 650M) use rotary positions. Contact prediction parameters are unused.

The tested default weight file has SHA-256 `612d676d22c52953e27e923f8d402cd412548965539516d0c3ec98248e612f7f`. Check its digest with `sha256sum`. The default directory is `data/` next to [api.py](api.py) when `SAPROT_DATA` is unset. The process caches one checkpoint by resolved directory and execution device. Switching devices replaces the cached model. Restart after replacing files in place.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("saprot", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run saprot --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/protein_representation/saprot
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `tokens_a` | `string` | Yes | `—` |  |
| `tokens_b` | `string | null` | No | `None` |  |
| `include_unknown` | `boolean` | No | `True` |  |
| `task` | `string` | No | `'similarity'` | Use one record for tokenize or embedding. Use two records for similarity or differences. Use alignment_summary for two rows of equal width. A gap is --. |
| `device` | `string` | No | `'cpu'` | Choose the encoder device for embedding or similarity. Leave cpu for all other tasks. |
| `checkpoint` | `string` | No | `'default'` | Use the default local SaProt directory or select a specific size. No network fallback. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** The CPU checks used Python 3.11.17, PyTorch 2.11.0 and Transformers 4.57.6. Peak memory depends on the checkpoint and input lengths. No GPU is required.

The bundled pair was also checked with SaProt AF2 35M on an NVIDIA A100 80 GB PCIe using PyTorch 2.11.0 with CUDA 12.8. The CPU and CUDA cosines agreed within an absolute tolerance of `1e-5`. To repeat the [device check](test_api.py), run `python -c "from test_api import test_pair_device; test_pair_device()"` in this directory. On a CPU-only host it checks automatic CPU selection and explicit CUDA rejection.

This interface consumes existing paired tokens. It does not infer 3Di symbols from raw sequences or coordinates. Pairwise tasks take two existing records. Differences are descriptive only. The tool does not generate variants, estimate their effects or search a database.

**Troubleshooting:**

A raw amino acid string is invalid. Keep the case and the # symbols as supplied. If loading fails, check the directory and the installed versions with `bash install.sh --check`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/westlake-repl/SaProt
- https://huggingface.co/westlake-repl/SaProt_35M_AF2
- https://huggingface.co/westlake-repl/SaProt_650M_AF2
```

### License

```yaml
software: Apache-2.0 (Transformers)
weights: MIT (model card)
data: No database required.
reference: https://huggingface.co/westlake-repl/SaProt_35M_AF2
redistribution: Check original notices before sharing any weights.
```

### Citation

```bibtex
@misc{saprot,
  title = {SaProt},
  howpublished = {\url{https://github.com/westlake-repl/SaProt}}
}
```
