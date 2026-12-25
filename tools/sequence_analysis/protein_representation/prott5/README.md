# ProtT5

![ProtT5 Banner](assets/banner.jpg)

**ProtT5** is an encoder–decoder Transformer protein language model from the ProtTrans project that produces contextualized per-residue and whole-sequence embeddings from single amino acid sequences. Its alignment-free representations perform strongly on secondary-structure, subcellular-localization, and protein-function prediction benchmarks.

ProtT5-XL-UniRef50 is pretrained with a T5 masked denoising objective on BFD and UniRef50 using a SentencePiece tokenizer over space-separated uppercase amino acids, mapping rare or ambiguous symbols (`U`, `Z`, `O`, `B`) to `X`. During inference, only the 24-layer T5 encoder is evaluated, and final-layer residue hidden states $h_i \in \mathbb{R}^{1024}$ (excluding padding and the end-of-sequence token) are mean-pooled into a 1,024-dimensional sequence vector for retrieval and pairwise comparison:

$$\bar{h}(x) = \frac{1}{L}\sum_{i=1}^{L} h_i, \qquad \mathrm{sim}(u, v) = \frac{\bar{h}(u)^\top \bar{h}(v)}{\lVert \bar{h}(u) \rVert_2 \,\lVert \bar{h}(v) \rVert_2}.$$

In enzyme discovery and engineering, ProtT5 embeddings serve as compact sequence representations for predicting enzyme kinetics, optimal pH and temperature, solubility, localization, and functional similarity across enzyme variants.

**In ZymeKit:** This wrapper runs a local ProtT5-XL-UniRef50 encoder on CPU or CUDA to compute 1,024-dimensional mean-pooled embeddings (`embedding`) and pairwise cosine similarity and Euclidean distance (`similarity`) with configurable rare-residue handling (`map_to_x` or `reject`), alongside model-free `tokenize`, `differences`, and `alignment_summary` utilities.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run prott5 --example
python zymekit.py run prott5 --file tools/sequence_analysis/protein_representation/prott5/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/protein_representation/prott5
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/agemagician/ProtTrans
- https://huggingface.co/Rostlab/prot_t5_xl_uniref50
- https://doi.org/10.1109/TPAMI.2021.3095381

**License**: Apache-2.0 (Transformers)

**Citation**:
```bibtex
@article{elnaggar2022prottrans,
  author = {Elnaggar, Ahmed and Heinzinger, Michael and Dallago, Christian and Rehawi, Ghalia and Wang, Yu and Jones, Llion and Gibbs, Tom and Feher, Tamas and Angerer, Christoph and Steinegger, Martin and Bhowmik, Debsindhu and Rost, Burkhard},
  title = {{ProtTrans}: Toward Understanding the Language of Life Through Self-Supervised Learning},
  journal = {IEEE Transactions on Pattern Analysis and Machine Intelligence},
  year = {2022},
  volume = {44},
  number = {10},
  pages = {7112--7127},
  doi = {10.1109/TPAMI.2021.3095381}
}
```
