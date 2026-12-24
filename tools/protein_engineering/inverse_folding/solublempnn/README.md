# SolubleMPNN

![SolubleMPNN Banner](assets/banner.jpg)

Standalone Python API (`api.py`).

Solubility-biased ProteinMPNN variant trained on soluble PDB structures to improve recombinant expression and solubility ([dauparas/ProteinMPNN](https://github.com/dauparas/ProteinMPNN)).

SolubleMPNN is a solubility-biased variant of ProteinMPNN trained exclusively on soluble protein structures from the PDB (excluding transmembrane proteins). By shifting surface amino-acid preferences away from hydrophobic patches, it substantially improves soluble expression and experimental yield in *E. coli* while preserving the structural fidelity of the original architecture.

In ZymeKit, the standalone API accepts a protein backbone PDB (`pdb_path`), `chains` to design, optional `fixed_residues`, `num_sequences`, `temperature`, and `seed`. It returns soluble-biased designed sequences along with `overall_confidence` and `seq_recovery` against the native sequence.

**Scientific use cases:**
- Solubilizing membrane-derived or aggregation-prone enzymes for biochemical characterization.
- Improving recombinant *E. coli* soluble expression yields.
- Redesigning solvent-exposed surfaces while preserving a buried catalytic core.

SolubleMPNN shares the exact ProteinMPNN autoregressive graph neural network architecture over backbone coordinates ($N, C_\alpha, C, O$), retrained solely on soluble protein structures with transmembrane proteins omitted. Sequences are decoded over a random permutation $\pi$:

$$\log p_\theta(x \mid X) = \sum_{t=1}^{L} \log p_\theta\!\left(x_{\pi(t)} \mid x_{\pi(<t)}, X\right).$$

Training exclusively on soluble folds biases the learned conditional distributions toward polar and charged solvent-exposed residues without changing inference speed or API behavior.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus `source/` and `model_params/solublempnn_v_48_020.pt` from the LigandMPNN/ProteinMPNN distribution.
- **Environment variable**: Set `SOLUBLEMPNN_DATA` (or `LIGANDMPNN_DATA`).

## Quickstart
### Python (`zymekit`)
```python
import zymekit

result = zymekit.run("solublempnn", **request)
```

### CLI (`zymekit.py`)
```bash
python3 zymekit.py run solublempnn @examples/request.json
```

### Standalone `api.py`
```bash
python3 tools/protein_engineering/inverse_folding/solublempnn/test_api.py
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
- Not intended for designing transmembrane helices.
- Side-chain packing is not performed by this standalone API.
- Requires local `SOLUBLEMPNN_DATA` or `LIGANDMPNN_DATA`.

## Sources & Citation

**Source**:
- https://github.com/dauparas/LigandMPNN

**License**: MIT for the inspected parent code only

**Citation**:
```bibtex
@misc{solublempnn,
  title = {SolubleMPNN},
  howpublished = {\url{https://github.com/dauparas/LigandMPNN}}
}
```
