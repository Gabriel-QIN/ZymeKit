# ESM3 Open Small

Tokenize a supplied sequence with the ESM3 SDK or compare observed differences in two supplied records. Model inference is unavailable in this MCP release. Use alignment_summary on two aligned rows with - marking one gap. Original repository: <https://github.com/evolutionaryscale/esm>.

![ESM3 Banner](assets/banner.jpg)

## What It Does

Compare two existing sequences using a local ESM3 Open Small snapshot. The local MCP release exposes `tokenize`, `differences` and `alignment_summary`. The Open Small checkpoint was unavailable during review. Embedding and similarity are unverified Python operations. Use `task="tokenize"` with the local SDK alone. Literal comparisons require only Python.

Choose `task="embedding"` for a single pooled vector or `task="differences"` for changes already present in two equal-length inputs. Use `task="alignment_summary"` for a supplied alignment with gaps. Both `embedding` and the default `similarity` task report the device that produced the result.

**Scientific use cases:**

Compare two supplied records in one checkpoint's representation space. The adapter accepts no structural or functional annotations.

- **Inputs:** `sequence_a`, `sequence_b`, `pooling`, `task`, `device`.

## How It Works

The adapter reads only the sequence track and pools the SDK's final representations without the start and end tokens. It reports two global distances and a count of literal differences when the records have equal lengths.

ESM3 is a multimodal generative protein language model trained over sequence, structure, and function tracks. Embeddings are pooled from the hidden representations of the sequence track.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("esm3", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run esm3 --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/protein_representation/esm3
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/evolutionaryscale/esm
- https://huggingface.co/biohub/esm3-sm-open-v1
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://github.com/evolutionaryscale/esm
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{esm3,
  title = {ESM-3},
  howpublished = {\url{https://github.com/evolutionaryscale/esm}}
}
```
