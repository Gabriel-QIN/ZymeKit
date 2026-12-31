# ESM3

![ESM3 Banner](assets/banner.jpg)

**ESM3** is a multimodal generative protein language model trained jointly across amino acid sequence, 3D atomic structure, and functional annotation tracks. By modeling all three modalities within a shared latent space, its sequence-track representations capture evolutionary and structural signals that complement purely sequence-trained language models.

ESM3 encodes discrete sequence, structure, and function tokens through a deep Transformer architecture trained with masked generative modeling over natural and predicted protein datasets. For sequence-only analysis with the 48-layer ESM3 Open Small model, amino acid sequences are tokenized on the sequence track without structural or functional prompts, and final-layer per-residue hidden states (1,536 dimensions, excluding start and end tokens) can be pooled into fixed-length sequence vectors.

In enzyme discovery and engineering, ESM3 sequence-track representations provide a multimodal latent space for comparing enzyme variants, auditing tokenization and sequence differences, and analyzing catalytic families alongside sequence-only encoders.

**In ZymeKit:** The published MCP interface executes model-free sequence-track `tokenize`, `differences`, and `alignment_summary` operations on CPU using the local ESM3 SDK (`inference_executed: false`). Direct Python calls to `api.py` additionally support mean- or max-pooled 1,536-dimensional `embedding` and pairwise `similarity` when a local ESM3 Open Small snapshot (`esm3_sm_open_v1.pth`) is supplied.

## Installation & Model Weights

For an existing Python 3.12 environment on Linux x86-64, verify the SDK and tokenize the first example record without any model files.

```bash
PYTHON_BIN=python bash install.sh --check-sdk
python example.py --tokenize
```

For full model checks, use an authorized local copy of the original snapshot.

```bash
export ESM3_DATA="/path/to/esm3-sm-open-v1"
PYTHON_BIN=python bash install.sh --check-model
python example.py --compare
```

The SDK check verifies vocabulary IDs, literal comparisons and missing-checkpoint errors. The standard `--check` also tests inference when `ESM3_DATA` is set or a local checkpoint exists. Use `--check-model` to require weights and fail on their absence. To create a new Conda environment, set `HTTPS_PROXY` for package downloads and run `bash install.sh`. The default prefix is `$HOME/.conda/envs/enzyme-esm3`. Override it with `TOOL_PREFIX`. A new offline Conda prefix with Python 3.12.16 passed the SDK checks, dependency checks and tokenization example. The model checkpoint was unavailable.

All checks use `$TOOL_PREFIX/bin/python` when `TOOL_PREFIX` is set. Relative prefixes start in the calling directory. A missing interpreter fails the check even if `PYTHON_BIN` is available. Running `bash install.sh` reuses the selected prefix without a proxy when its pinned packages match. For offline setup, set `CONDA_OFFLINE=true` and point `PIP_FIND_LINKS` at a local wheel directory for any missing packages.

### Model Weights & Assets

Point `ESM3_DATA` at a snapshot containing `data/weights/esm3_sm_open_v1.pth`. The fallback root is `checkpoint/` beside [api.py](api.py). Verify the digest against the publisher's release. No digest was available locally. The adapter loads local files only. It caches one model by resolved directory and device. The checked SDK was esm 3.5.0 with PyTorch 2.13.0 and Accelerate 1.14.0. See [requirements.txt](requirements.txt).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run esm3 --example
python zymekit.py run esm3 --file tools/sequence_analysis/protein_representation/esm3/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/protein_representation/esm3
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `sequence_a` | `string` | Yes | `—` |  |
| `sequence_b` | `string | null` | No | `None` |  |
| `pooling` | `string` | No | `'mean'` | Keep the default. The published operations do not pool vectors. |
| `task` | `string` | No | `—` | Required in MCP. Tokenize one record or compare two equal-length records without inference. Use alignment_summary for two rows of equal width. A gap is -. |
| `device` | `string` | No | `'cpu'` | The published SDK tasks run on CPU. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** Model comparison defaults to CPU. CUDA requires a compatible PyTorch build and a visible GPU. The authorized checkpoint was unavailable, so CPU and CUDA inference, numerical parity and memory use remain unverified.

No variant generation, variant effects, structure prediction or search. Other ESM checkpoints are incompatible. The MCP schema requires an explicit SDK or comparison task. Installing a model does not publish the unverified tasks.

**Troubleshooting:**

`MISSING_WEIGHTS` means the required snapshot file was absent. The root must include the `data` directory. A successful tokenizer check alone cannot verify model inference.

## Sources & Citation

**Source**:
- https://github.com/evolutionaryscale/esm
- https://doi.org/10.1126/science.ads0018
- https://huggingface.co/biohub/esm3-sm-open-v1

**Citation**:
```bibtex
@article{hayes2025esm3,
  author = {Hayes, Thomas and Rao, Roshan and Akin, Halil and Sofroniew, Nicholas J. and Oktay, Deniz and Lin, Zeming and Verkuil, Robert and Tran, Vincent Q. and Deaton, Jonathan and Wiggert, Marius and Badkundri, Rohil and Shafkat, Irhum and Gong, Jun and Derry, Alexander and Molina, Raul S. and Thomas, Neil and Khan, Yousuf A. and Mishra, Chetan and Kim, Carolyn and Bartie, Liam J. and Nemeth, Matthew and Hsu, Patrick D. and Sercu, Tom and Candido, Salvatore and Rives, Alexander},
  title = {Simulating 500 million years of evolution with a language model},
  journal = {Science},
  year = {2025},
  volume = {387},
  number = {6736},
  pages = {850--858},
  doi = {10.1126/science.ads0018}
}
```
