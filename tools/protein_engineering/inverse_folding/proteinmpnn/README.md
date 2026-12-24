# ProteinMPNN

Standalone Python API (`api.py`).

Message-passing neural network for robust de novo protein sequence design conditioned on 3D backbone coordinates ([dauparas/ProteinMPNN](https://github.com/dauparas/ProteinMPNN)).

## What It Does

ProteinMPNN is a widely adopted deep-learning inverse-folding method that designs robust, foldable amino-acid sequences for arbitrary 3D protein backbones, including monomers, homo-oligomers, and multi-chain complexes. It has been extensively validated experimentally across de novo folds, cyclic assemblies, and enzyme scaffolds, typically raising both sequence recovery and expression success rates over classical energy-based redesign.

In ZymeKit, the standalone API accepts a protein backbone PDB (`pdb_path`), `chains` to design, optional `fixed_residues`, `num_sequences`, `temperature`, and `seed`. It returns designed amino-acid sequences along with `overall_confidence` scores and `seq_recovery` against the native sequence.

**Scientific use cases:**
- Sequence design for RFdiffusion-generated or other de novo backbones.
- Fixed-residue active-site and motif scaffolding.
- Consensus-biased redesign to improve folding stability and robustness.
- Generating diverse candidate libraries for enzyme screening.

## How It Works

ProteinMPNN represents each protein backbone as a $k$-nearest-neighbor graph built from backbone atom coordinates ($N, C_\alpha, C, O$) and inter-residue distance and orientation features. It passes messages through an encoder–decoder network and decodes sequences autoregressively over a random permutation $\pi$ so any subset of residues can be held fixed or tied:

$$\log p_\theta(x \mid X) = \sum_{t=1}^{L} \log p_\theta\!\left(x_{\pi(t)} \mid x_{\pi(<t)}, X\right).$$

At sampling temperature $T > 0$, each residue is drawn from $p_T(a) \propto \exp(\ell_a / T)$, trading off recovery against sequence diversity.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus `source/` (`data_utils.py`, `model_utils.py`) and `model_params/proteinmpnn_v_48_020.pt` from the LigandMPNN/ProteinMPNN distribution.
- **Environment variable**: Set `PROTEINMPNN_DATA` (or `LIGANDMPNN_DATA`).

## Quickstart
### Python (`zymekit`)
```python
import zymekit

result = zymekit.run("proteinmpnn", **request)
```

### CLI (`zymekit.py`)
```bash
python3 zymekit.py run proteinmpnn @examples/request.json
```

### Standalone `api.py`
```bash
python3 tools/protein_engineering/inverse_folding/proteinmpnn/test_api.py
```

### Interactive Notebook
See [example.ipynb](example.ipynb) for a step-by-step walkthrough.

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string` | Yes | — | Path to an input PDB structure file. |
| `chains` | `array \| null` | No | — | Optional list of chain IDs to design (e.g. ['C']). Defaults to all chains. |
| `num_sequences` | `integer` | No | `2` | Number of sequences to sample. |
| `temperature` | `number` | No | `0.1` | Sampling temperature. |
| `seed` | `integer` | No | `111` | Random seed for reproducible sampling. |
| `fixed_residues` | `array \| null` | No | — | Optional list of residue IDs to keep fixed (e.g. ['C1', 'C2']). |
| `device` | `string` | No | `cpu` | Compute device for inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` |  |
| `inference_executed` | `boolean` |  |
| `device` | `string` |  |
| `chains` | `array` |  |
| `native_sequence` | `string` |  |
| `sequence_length` | `integer` |  |
| `temperature` | `number` |  |
| `seed` | `integer` |  |
| `designs` | `array` |  |

## Limitations & Troubleshooting
- Side-chain packing is not performed by this standalone API.
- Multi-chain complexes are joined with `:` in output sequences.
- Ensure `PROTEINMPNN_DATA` or `LIGANDMPNN_DATA` points to valid local weights.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/dauparas/ProteinMPNN
catalog_id: proteinmpnn
web_id: proteinmpnn
source_record: legacy
attribution: Dauparas et al. (2022). *Robust deep learning–based protein sequence design using ProteinMPNN*.
  Science 378, 49–56.
source_readme_sha256: 52d37fc1b25fc5a8d421bfcaf7cdf8cfe61cafcb5100af88f3723cc9b20a4272
```

### License

```yaml
data: unverified
redistribution: The reference inventory identifies MIT for the released code and model files. Preserve
  the applicable copyright and permission notices and check separately sourced assets.
reference: https://github.com/dauparas/ProteinMPNN
software: MIT
weights: MIT for original release
evidence: The archived README names ProteinMPNN and LigandMPNN under MIT. The inspected software notice credits Justas Dauparas (2024). The checkpoint revision remains unverified.
documentation_images: No third-party artwork included. Image rights have not been verified.
packaging: Catalog documentation only. No source distribution, program, data or model weights are bundled.
license_sha256: 8af7ba31868e08e8949e20ce2ef3c0b1d0ef78c9358c91563a60a9fe3b36c9ea
```

### Citation

```bibtex
@misc{proteinmpnn,
  title = {ProteinMPNN},
  howpublished = {\url{https://github.com/dauparas/ProteinMPNN}}
}

@article{dauparas2022robust,
  title = {Robust deep learning--based protein sequence design using {ProteinMPNN}},
  author = {Dauparas, Justas and Anishchenko, Ivan and Bennett, Nathaniel and Bai, Hua and Ragotte, Robert J. and Milles, Lukas F. and Wicky, Basile I. M. and Courbet, Alexis and de Haas, Rob J. and Bethel, Neville and others},
  journal = {Science},
  volume = {378},
  number = {6615},
  pages = {49--56},
  year = {2022}
}
```
