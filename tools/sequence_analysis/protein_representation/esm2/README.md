# ESM-2

Compute a whole-record ESM-2 embedding or pair similarity. The differences task compares existing equal-length records without a model. Inspect local vocabulary IDs with tokenize without running the model. Use alignment_summary on two aligned rows with - marking one gap. Original repository: <https://github.com/facebookresearch/esm>.

![ESM-2 Banner](assets/banner.jpg)

## What It Does

ESM-2 is a family of Transformer protein language models pretrained with masked language modeling on UniRef50 that captures evolutionary, structural, and functional properties directly from single amino acid sequences. Pooled ESM-2 embeddings are widely used as general-purpose sequence features for remote homology detection, function prediction, and enzyme engineering.

This toolkit computes local ESM-2 pooled embeddings (`task="embedding"`) and pairwise cosine/Euclidean similarity (`task="similarity"`), alongside lightweight inspection tasks (`tokenize`, `differences`, and `alignment_summary`) that require no model forward pass.

**Scientific use cases:**

Compare global sequence representations of enzyme variants or homologs, extract fixed-length embeddings for downstream modeling, or inspect tokenization and literal residue differences before running inference.

- **Inputs:** `sequence_a`, `sequence_b`, `pooling`, `task`, `device`, `checkpoint`.

## How It Works

The final Transformer hidden layer produces one contextualized vector per amino acid residue. Padding and special start/end tokens are stripped before pooling (mean or other configured reduction) to yield a fixed-length sequence representation.

### Mathematical formulation

Given a protein sequence $x = (x_1, \dots, x_L)$ over the amino acid alphabet $\mathcal{A}$, ESM-2 is trained with the masked language modeling (MLM) objective over a randomly masked index set $\mathcal{M} \subset \{1, \dots, L\}$:

$$\mathcal{L}_{\text{MLM}}(\theta) = -\sum_{i \in \mathcal{M}} \log p_\theta\!\left(x_i \mid x_{\setminus \mathcal{M}}\right).$$

Per-residue hidden states $h_i \in \mathbb{R}^d$ from the final Transformer layer are mean-pooled to yield a fixed-length sequence embedding, and two proteins $u, v$ are compared via cosine similarity:

$$\bar{h}(x) = \frac{1}{L}\sum_{i=1}^{L} h_i, \qquad \mathrm{sim}(u, v) = \frac{\bar{h}(u)^\top \bar{h}(v)}{\lVert \bar{h}(u) \rVert_2 \,\lVert \bar{h}(v) \rVert_2}.$$

- **Original repository**: [facebookresearch/esm](https://github.com/facebookresearch/esm)

ESM-2 is a masked-language-model Transformer trained on UniRef50. Mean-pooled embeddings average the final hidden states $h_i \in \mathbb{R}^d$ over sequence length $L$:

$$\mathbf{e} = \frac{1}{L}\sum_{i=1}^{L} h_i$$

Pairwise similarity is computed via cosine similarity $\cos(\mathbf{e}_a, \mathbf{e}_b)$.

## Installation & Model Weights

On Linux x86-64, point the tool at a trusted local copy of [facebook/esm2_t6_8M_UR50D](https://huggingface.co/facebook/esm2_t6_8M_UR50D). Use a separate directory for each checkpoint. Run from this toolkit directory.

```bash
export ESM2_DATA="/path/to/esm2_t6_8M_UR50D"
PYTHON_BIN=python bash install.sh --check
python example.py
```

The check runs the tests in the selected environment. For a new installation, set `HTTPS_PROXY` for package downloads and run `bash install.sh`. It installs [requirements.txt](requirements.txt) in the Conda prefix `$TOOL_PREFIX` or `$HOME/.conda/envs/enzyme-esm2`. Activate that prefix before using Python. Weights are never downloaded by the adapter.

All checks use `$TOOL_PREFIX/bin/python` when `TOOL_PREFIX` is set. Relative prefixes start in the calling directory. A missing interpreter fails the check even if `PYTHON_BIN` is available. Running `bash install.sh` reuses the selected prefix without a proxy when its pinned packages match. For offline setup, set `CONDA_OFFLINE=true` and point `PIP_FIND_LINKS` at a local wheel directory for any missing packages.

### Model Weights & Assets

For the default Transformers backend, keep `model.safetensors`, `config.json`, `vocab.txt`, `tokenizer_config.json` and `special_tokens_map.json` together. The t6 8M and t33 650M releases were tested. Neither requires an index.

Native fair-esm releases are an independent option. Reuse an existing installation with PyTorch and `fair-esm==2.0.0`. Put each release's original `.pt` file and matching `-contact-regression.pt` file together. The loader checks both, maps the archive read-only from the local file system and verifies the full state dictionary. Only the final hidden states contribute to the pooled output. The contact head is never invoked.

| checkpoint | Native file stem | Directory variable | Layers | Vector width |
|---|---|---|---|---|
| 35M | esm2_t12_35M_UR50D | ESM2_35M_DATA | 12 | 480 |
| 650M | esm2_t33_650M_UR50D | ESM2_650M_DATA | 33 | 1280 |
| 15B | esm2_t48_15B_UR50D | ESM2_15B_DATA | 48 | 5120 |

A native size uses the named directory, falling back to `ESM2_DATA` when its own variable is unset. Missing files or mismatched configuration raise an error. The service can configure the same directories as `asset_variants` on its local ESM-2 profile. Set the default `assets` directory to the Transformers release used by [example.py](example.py). A request can select only the named sizes. Paths remain local.

The tested default weight file has SHA-256 `24c5fa474c48f3b754b86efe752d5f189d2bcd88190fa2270fc92b2ef3034189`. Check its digest with `sha256sum`. The default directory is `data/` next to [api.py](api.py) when `ESM2_DATA` is unset. The process caches one checkpoint by resolved directory and execution device. Switching devices replaces the cached model. Restart after replacing files in place.

To verify a native archive independently of the Transformers directory, run the following from this toolkit with an existing environment.

```bash
export ESM2_35M_DATA="/path/to/esm2-checkpoints"
PYTHON_BIN=python bash install.sh --check-native 35M
python -c 'from api import run; from example import request; print(run(**request, checkpoint="35M"))'
```

The [release checks](test_api.py) compare both pooling modes to two independent, unpadded CPU calls to the official fair-esm loader on the bundled example. The absolute tolerances are `1e-5` for cosine and `1e-4` for Euclidean distance.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("esm2", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run esm2 --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/protein_representation/esm2
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence_a` | `string` | Yes | `—` |  |
| `sequence_b` | `string | null` | No | `None` |  |
| `pooling` | `string` | No | `'mean'` |  |
| `task` | `string` | No | `'similarity'` | Use one record for tokenize or embedding. Use two records for similarity or differences. Use alignment_summary for two rows of equal width. A gap is -. |
| `device` | `string` | No | `'cpu'` | Choose the encoder device for embedding or similarity. Leave cpu for all other tasks. |
| `checkpoint` | `string` | No | `'default'` | The configured Transformers model or an explicitly selected native fair-esm checkpoint. A missing release fails locally. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** The CPU checks used Python 3.11.17, PyTorch 2.11.0 and Transformers 4.57.6. Peak memory depends on the checkpoint and input lengths. No GPU is required.

The 15B archive expands to about 56 GiB of FP32 parameters before temporary buffers or file-backed pages. Check available memory before explicitly requesting it. It is never selected automatically. Native archive checks used CPU. Reuse one Python process for repeated comparisons since each stdio call starts a new worker.

The bundled pair was also checked with ESM-2 8M on an NVIDIA A100 80 GB PCIe using PyTorch 2.11.0 with CUDA 12.8. The CPU and CUDA cosines agreed within an absolute tolerance of `1e-5`. To repeat the [device check](test_api.py), run `python -c "from test_api import test_pair_device; test_pair_device()"` in this directory. On a CPU-only host it checks automatic CPU selection and explicit CUDA rejection.

The adapter performs no alignment. An offset count is meaningful only for records already in register. Pairwise tasks take two existing records. Differences are descriptive only. The tool does not generate variants, estimate their effects or search a database.

**Troubleshooting:**

Remove FASTA labels and whitespace. Use gaps only in alignment_summary. Only the 20 standard letters are accepted. If loading fails, check the directory and the installed versions with `bash install.sh --check`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/facebookresearch/esm
- https://huggingface.co/facebook/esm2_t6_8M_UR50D
- https://huggingface.co/facebook/esm2_t33_650M_UR50D
- https://github.com/facebookresearch/esm/blob/v2.0.0/esm/pretrained.py
```

### License

```yaml
software: Apache-2.0 (Transformers), MIT (fair-esm)
weights: MIT (model card)
data: No database required.
reference: https://huggingface.co/facebook/esm2_t6_8M_UR50D
redistribution: Check original notices before sharing any weights.
```

### Citation

```bibtex
@misc{esm2,
  title = {ESM-2},
  howpublished = {\url{https://github.com/facebookresearch/esm}}
}
```
