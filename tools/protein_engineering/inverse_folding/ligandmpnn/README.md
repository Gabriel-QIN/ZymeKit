# LigandMPNN

![LigandMPNN Banner](assets/banner.jpg)

Standalone Python API (`api.py`).

Atomic-context message-passing neural network for designing amino-acid sequences around proteins, small-molecule ligands, nucleotides, and metal ions ([dauparas/LigandMPNN](https://github.com/dauparas/LigandMPNN)).

LigandMPNN is an atomic-context-aware inverse-folding neural network that designs protein sequences explicitly around bound small-molecule ligands, cofactors, nucleotides, and metal ions. By modeling full non-protein atomic environments rather than backbone coordinates alone, it outperforms backbone-only designers in recovering native active-site chemistry and stabilizing functional pockets.

In ZymeKit, the standalone API accepts a protein–ligand or cofactor PDB (`pdb_path`), `chains` to design, optional `fixed_residues`, `num_sequences`, `temperature`, and `seed`. It returns designed amino-acid sequences together with overall confidence scores and sequence recovery relative to the native input sequence.

**Scientific use cases:**
- Active-site redesign around bound substrates, inhibitors, or cofactors.
- Metal-binding site engineering and coordination-shell tuning.
- Optimizing protein–ligand interface packing and selectivity.
- Generating diverse enzyme libraries while holding catalytic residues fixed.

LigandMPNN extends ProteinMPNN with an additional atomic context graph that encodes nearby non-protein atoms (ligands, metals, DNA/RNA) in each residue's local backbone coordinate frame. This allows message passing to couple side-chain identity choices directly with steric, electrostatic, and polar contacts from the ligand environment.

Sequences are decoded autoregressively over a random permutation $\pi$:

$$\log p_\theta(x \mid X, A) = \sum_{t=1}^{L} \log p_\theta\!\left(x_{\pi(t)} \mid x_{\pi(<t)}, X, A\right),$$

where $X$ denotes backbone coordinates and $A$ denotes the surrounding atomic context features.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus the `source/` modules and `model_params/ligandmpnn_v_32_010_25.pt` from `dauparas/LigandMPNN`.
- **Environment variable**: Set `LIGANDMPNN_DATA` to the LigandMPNN directory containing `source/` and `model_params/`.

## Quickstart
### Python (`zymekit`)
```python
import zymekit

result = zymekit.run("ligandmpnn", **request)
```

### CLI (`zymekit.py`)
```bash
python3 zymekit.py run ligandmpnn @examples/request.json
```

### Standalone `api.py`
```bash
python3 tools/protein_engineering/inverse_folding/ligandmpnn/test_api.py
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
- Side-chain packing is not run by this standalone API wrapper.
- Multi-chain sequences are joined with `:` in the output.
- Missing `LIGANDMPNN_DATA` or checkpoint files returns a structured error without remote fallback.

## Sources & Citation

**Source**:
- https://github.com/dauparas/LigandMPNN

**License**: MIT

**Citation**:
```bibtex
@misc{ligandmpnn,
  title = {LigandMPNN},
  howpublished = {\url{https://github.com/dauparas/LigandMPNN}}
}

@article{dauparas2025atomic,
  title = {Atomic context-conditioned protein sequence design using {LigandMPNN}},
  author = {Dauparas, Justas and Lee, Gyu Rie and Pecoraro, Robert and An, Linna and Anishchenko, Ivan and Glasscock, Cameron and Baker, David},
  journal = {Nature Methods},
  volume = {22},
  number = {4},
  pages = {717--723},
  year = {2025}
}
```
