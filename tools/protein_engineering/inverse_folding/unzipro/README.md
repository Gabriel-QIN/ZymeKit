# unZipro

![unZipro Banner](assets/banner.jpg)

**unZipro** is a structure-conditioned inverse-folding model that predicts per-residue amino-acid probabilities and sequence recovery from a 3D protein structure to guide low-screening-burden protein evolution.

unZipro encodes protein backbone geometry into learned residue-level structural representations conditioned on local coordinates and neighboring context. From those representations, it outputs temperature-scaled amino-acid probability distributions $p_\theta(x_i \mid X)$ over the 20 standard residues, enabling rapid estimation of structure-compatible sequences, cross-entropy loss, and sequence recovery metrics.

In enzyme discovery and engineering, unZipro serves as a lightweight, independent inverse-folding consensus evaluator alongside models such as ProteinMPNN and ESM-IF1, helping assess sequence–structure compatibility on designed enzyme backbones and focus mutational libraries for minimal experimental screening.

**In ZymeKit:** The standalone wrapper runs local inference with the pretrained unZipro model given an input `pdb_path`, softmax `temperature` (default `1.0`), and compute `device`. It returns `designed_sequence`, `native_sequence`, `loss`, `seq_recovery`, and `mean_confidence`.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Conda environment**: `unZipro` (`/path/to/local_env`) when available.
- **Environment variable**: Set `UNZIPRO_DATA` to the directory containing original source and weights.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run unzipro --example
python zymekit.py run unzipro --file tools/protein_engineering/inverse_folding/unzipro/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/inverse_folding/unzipro
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string` | Yes | — | Path to an input PDB structure file. |
| `temperature` | `number` | No | `1.0` | Softmax temperature for confidence scoring. |
| `device` | `string` | No | `cpu` | Compute device for inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `sequence_length` | `integer` |  |
| `temperature` | `number` |  |
| `loss` | `number` |  |
| `native_sequence` | `string` |  |
| `designed_sequence` | `string` |  |
| `seq_recovery` | `number` |  |
| `mean_confidence` | `number` |  |

## Limitations & Troubleshooting
- Requires local `UNZIPRO_DATA` assets and the compatible `unZipro` environment.
- Returns an explicit error if weights or dependencies are missing.

## Sources & Citation

**Source**:
- https://github.com/Gabriel-QIN/unZipro

**License**: Apache-2.0

**Citation**:
```bibtex
@article{qin2026simplifying,
  title = {Simplifying in silico protein evolution with minimal screening by {unZipro}},
  author = {Qin, Z. and Zhao, S. and Deng, Z. and Si, X. and Cheng, X. and Zhang, Z. and Zhang, Y. and Han, X. and Zhang, J. and Chen, Y. and Liu, X. and Li, J. and Fu, L. and You, L. and Murray, J. W. and Liu, H. and Li, H. and Li, C. and Wu, S. and Li, J. and Chen, Z. and Song, J. and Wang, D. and Ji, X.},
  journal = {Molecular Cell},
  year = {2026}
}
```
