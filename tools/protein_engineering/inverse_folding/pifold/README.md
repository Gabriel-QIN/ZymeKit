# PiFold

![PiFold Banner](assets/banner.jpg)

**PiFold** is a fast, one-shot graph neural network for backbone-conditioned protein inverse folding that predicts entire amino-acid sequences in parallel.

PiFold replaces sequential autoregressive decoding with a parallel PiGNN encoder combining learnable virtual atoms with node, edge, and global attention layers trained on CATH 4.2 protein structures. Because each residue embedding integrates multi-scale backbone geometry simultaneously, all residue identities are predicted independently in a single forward pass:

$$p_\theta(x \mid X) = \prod_{i=1}^{L} p_\theta(x_i \mid X).$$

Eliminating sequential token generation dramatically reduces inference latency while maintaining competitive backbone-to-sequence recovery.

In enzyme discovery and engineering, PiFold supports high-throughput inverse folding across large de novo or homologous enzyme backbone libraries, rapid sequence-recovery benchmarking on structural test sets, and generating fast initial sequence seeds prior to autoregressive redesign or energy refinement.

**In ZymeKit:** The standalone wrapper runs one-shot inference with the CATH 4.2 PiFold checkpoint given an input `pdb_path`, an optional target `chain` (defaulting to the first ATOM chain), and a compute `device`. It returns `designed_sequence`, `native_sequence`, `seq_recovery`, and `mean_confidence`.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus the original PiFold source and checkpoint.
- **Environment variable**: Set `PIFOLD_DATA` to the PiFold directory containing source code and checkpoints.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run pifold --example
python zymekit.py run pifold --file tools/protein_engineering/inverse_folding/pifold/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/inverse_folding/pifold
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/A4Bio/PiFold

**Citation**:
```bibtex
@inproceedings{gao2023pifold,
  title = {{PiFold}: Toward effective and efficient protein inverse folding},
  author = {Gao, Zhangyang and Tan, Cheng and Chac{\'o}n, Pablo and Li, Stan Z.},
  booktitle = {International Conference on Learning Representations},
  year = {2023}
}
```
