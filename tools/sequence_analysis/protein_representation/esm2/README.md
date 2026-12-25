# ESM-2

![ESM-2 Banner](assets/banner.jpg)

**ESM-2** is a family of Transformer protein language models that learn evolutionary, structural, and functional representations directly from single amino acid sequences. By encoding contextual residue features without requiring multiple sequence alignments, it serves as a general-purpose sequence encoder across protein bioinformatics.

Pretrained on UniRef50 protein sequences across parameter scales from 8M to 15B using rotary positional embeddings, ESM-2 optimizes a masked language modeling (MLM) objective over a randomly masked residue set $\mathcal{M} \subset \{1, \dots, L\}$:

$$\mathcal{L}_{\text{MLM}}(\theta) = -\sum_{i \in \mathcal{M}} \log p_\theta\!\left(x_i \mid x_{\setminus \mathcal{M}}\right).$$

At inference time, per-residue hidden states from the final Transformer layer (excluding padding and special start/end tokens) are pooled into fixed-length protein embeddings for representation extraction and pairwise similarity comparison.

In enzyme discovery and engineering, ESM-2 embeddings are widely used as input features for enzyme function and EC classification, remote homology retrieval, family clustering, and comparing sequence representations across engineered variants.

**In ZymeKit:** This wrapper runs local ESM-2 checkpoints (Transformers 8M/650M or native `fair-esm` 35M/650M/15B) on CPU or CUDA to compute mean- or max-pooled sequence embeddings (`embedding`) and pairwise cosine similarity and Euclidean distance (`similarity`), alongside model-free `tokenize`, `differences`, and `alignment_summary` utilities.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run esm2 --example
python zymekit.py run esm2 --file tools/sequence_analysis/protein_representation/esm2/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/protein_representation/esm2
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/facebookresearch/esm
- https://doi.org/10.1126/science.ade2574
- https://huggingface.co/facebook/esm2_t6_8M_UR50D
- https://huggingface.co/facebook/esm2_t33_650M_UR50D

**License**: Apache-2.0 (Transformers), MIT (fair-esm)

**Citation**:
```bibtex
@article{lin2023esm2,
  author = {Lin, Zeming and Akin, Halil and Rao, Roshan and Hie, Brian and Zhu, Zhongkai and Lu, Wenting and Smetanin, Nikita and Verkuil, Robert and Kabeli, Ori and Shmueli, Yaniv and Dos Santos Costa, Allan and Fazel-Zarandi, Maryam and Sercu, Tom and Candido, Salvatore and Rives, Alexander},
  title = {Evolutionary-scale prediction of atomic-level protein structure with a language model},
  journal = {Science},
  year = {2023},
  volume = {379},
  number = {6637},
  pages = {1123--1130},
  doi = {10.1126/science.ade2574}
}
```
