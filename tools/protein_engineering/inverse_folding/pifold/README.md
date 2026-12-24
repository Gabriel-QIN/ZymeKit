# PiFold

Standalone Python API (`api.py`).

Fast one-shot graph neural network for backbone-conditioned protein inverse folding ([A4Bio/PiFold](https://github.com/A4Bio/PiFold)).

## What It Does

PiFold is a high-speed, one-shot graph neural network for backbone-conditioned protein inverse folding. Instead of generating residues sequentially, it predicts the entire amino-acid sequence in parallel, achieving competitive sequence recovery on standard benchmarks with orders-of-magnitude faster inference than autoregressive models.

In ZymeKit, the standalone API accepts a protein backbone PDB (`pdb_path`), target `chain`, and compute `device`. It returns the predicted one-shot amino-acid sequence, the native reference sequence, overall sequence recovery, and per-residue probability scores.

**Scientific use cases:**
- Rapid baseline sequence recovery benchmarking across structural test sets.
- High-throughput inverse folding on large de novo or homologous backbone libraries.
- Generating fast initial sequence seeds prior to autoregressive redesign or energy refinement.

## How It Works

PiFold replaces autoregressive decoding with a parallel **one-shot PiGNN** encoder augmented with learnable virtual atoms and node, edge, and global attention layers. Because each residue embedding integrates multi-scale geometric context simultaneously, all residue identities are predicted independently in a single forward pass:

$$p_\theta(x \mid X) = \prod_{i=1}^{L} p_\theta(x_i \mid X).$$

Eliminating sequential token generation dramatically reduces wall-clock latency while maintaining strong backbone-to-sequence recovery.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus the original PiFold source and checkpoint.
- **Environment variable**: Set `PIFOLD_DATA` to the PiFold directory containing source code and checkpoints.

## Quickstart
### Python (`zymekit`)
```python
import zymekit

result = zymekit.run("pifold", **request)
```

### CLI (`zymekit.py`)
```bash
python3 zymekit.py run pifold @examples/request.json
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
  note = {Catalog entry only. Original citation pending verification.}
}
```
