# PiFold

[Inverse Folding](../README.md) · `pifold` · [Implementation audit](../../../../TOOL_AUDIT.md)

Standalone Python API (`api.py`).

Fast one-shot graph neural network for backbone-conditioned protein inverse folding ([A4Bio/PiFold](https://github.com/A4Bio/PiFold)).

## What It Does
- **Inputs**: A protein backbone PDB file (`pdb_path`), target `chain`, and compute `device`.
- **Outputs**: Predicted one-shot amino-acid sequence, native sequence, sequence recovery, and per-residue probabilities/scores.
- **Use cases**: (1) Rapid baseline sequence recovery benchmarking; (2) High-throughput inverse folding on large backbone libraries; (3) Generating initial sequences before autoregressive refinement.

## How It Works
PiFold replaces autoregressive decoding with a parallel **one-shot PiGNN** encoder that uses virtual atoms and learnable node/edge/global attention to predict all residue identities simultaneously:

$$p_\theta(x \mid X) = \prod_{i=1}^{L} p_\theta(x_i \mid X).$$

This yields orders-of-magnitude faster inference than autoregressive decoders.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus the upstream PiFold source and checkpoint.
- **Environment variable**: Set `PIFOLD_DATA` to the PiFold directory containing source code and checkpoints.

## Quickstart
### Python (`zyme_tools`)
```python
import zyme_tools

result = zyme_tools.run("pifold", **request)
```

### CLI (`zyme_tools.py`)
```bash
python3 zyme_tools.py run pifold @examples/request.json
```

### Standalone `api.py`
```bash
python3 tools/protein_engineering/inverse_folding/pifold/test_api.py
```

### Interactive Notebook
See [example.ipynb](example.ipynb) for a step-by-step walkthrough.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string` | Yes | — | Path to an input PDB structure file. |
| `chain` | `string \| null` | No | — | Optional chain ID to design. Defaults to the first ATOM chain in the PDB. |
| `device` | `string` | No | `cpu` | Compute device for inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `chain` | `string` |  |
| `sequence_length` | `integer` |  |
| `native_sequence` | `string` |  |
| `designed_sequence` | `string` |  |
| `seq_recovery` | `number` |  |
| `mean_confidence` | `number` |  |

## Limitations & Troubleshooting
- One-shot decoding ignores explicit pairwise token sampling dependencies during generation.
- Multi-chain complex design and ligand context are not exposed in this wrapper.
- Requires `PIFOLD_DATA` pointing to local weights and source files.

## Sources, License, and Citation

### Sources

```yaml
references: []
status: Public source for this release has not been verified.
catalog_id: pifold
web_id: pifold
source_record: partial
attribution: The existing bibliography records the project name. It does not identify the revision used
  in the benchmark.
```

### License

```yaml
data: unverified
redistribution: Verify the benchmark distribution and the original method separately. The catalog establishes
  no rights to republish code, model files or data.
reference: unverified
software: unverified
weights: unverified
documentation_images: No third-party artwork included. Image rights have not been verified.
packaging: Catalog documentation only. No source distribution, program, data or model weights are bundled.
```

### Citation

```bibtex
@misc{pifold,
  title = {PiFold},
  note = {Catalog entry only. Upstream citation pending verification.}
}
```
