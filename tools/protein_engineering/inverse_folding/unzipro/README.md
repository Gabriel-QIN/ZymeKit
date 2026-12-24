# unZipro

![unZipro Banner](assets/banner.jpg)

Standalone Python API (`api.py`).

Structure-conditioned inverse-folding model predicting amino-acid sequence probabilities and recovery from a protein PDB structure.

unZipro is a structure-conditioned inverse-folding model that predicts amino-acid probability distributions and sequence recovery directly from a protein 3D backbone structure. It provides an independent, lightweight sequence–structure compatibility evaluator that complements graph- and Transformer-based inverse folders such as ProteinMPNN and ESM-IF1.

In ZymeKit, the standalone API accepts a protein backbone PDB (`pdb_path`), optional target `chain`, and compute `device`. It returns the predicted sequence, per-residue probability and confidence metrics, and native sequence recovery.

**Scientific use cases:**
- Running an independent inverse-folding consensus check alongside ProteinMPNN or ESM-IF1.
- Rapidly evaluating sequence recovery and residue confidence on designed protein backbones.

unZipro encodes protein backbone geometry into learned residue-level structural representations conditioned on local coordinates and neighboring context. From those representations, it predicts per-position amino-acid probability distributions $p_\theta(x_i \mid X)$ over the 20 standard residues, enabling fast estimation of structure-compatible sequences and recovery metrics.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Conda environment**: `unZipro` (`/mnt/data2024/zhqin/miniforge3/envs/unZipro/bin/python`) when available.
- **Environment variable**: Set `UNZIPRO_DATA` to the directory containing original source and weights.

## Quickstart
### Python (`zymekit`)
```python
import zymekit

result = zymekit.run("unzipro", **request)
```

### CLI (`zymekit.py`)
```bash
python3 zymekit.py run unzipro @examples/request.json
```

### Standalone `api.py`
```bash
/mnt/data2024/zhqin/miniforge3/envs/unZipro/bin/python tools/protein_engineering/inverse_folding/unzipro/test_api.py
```

### Interactive Notebook
See [example.ipynb](example.ipynb) for a step-by-step walkthrough.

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
@misc{unzipro,
  title = {unZipro},
  howpublished = {\url{https://github.com/Gabriel-QIN/unZipro}}
}

@article{qin2026simplifying,
  title = {Simplifying in silico protein evolution with minimal screening by {unZipro}},
  author = {Qin, Z. and Zhao, S. and Deng, Z. and Si, X. and Cheng, X. and Zhang, Z. and Zhang, Y. and Han, X. and Zhang, J. and Chen, Y. and Liu, X. and Li, J. and Fu, L. and You, L. and Murray, J. W. and Liu, H. and Li, H. and Li, C. and Wu, S. and Li, J. and Chen, Z. and Song, J. and Wang, D. and Ji, X.},
  journal = {Molecular Cell},
  year = {2026},
  note = {Bibliographic details follow the project README.}
}
```
