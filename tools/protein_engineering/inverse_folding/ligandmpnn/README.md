# LigandMPNN

![LigandMPNN Banner](assets/banner.jpg)

**LigandMPNN** is an atomic-context-aware inverse-folding neural network that designs protein sequences explicitly conditioned on bound small-molecule ligands, cofactors, nucleotides, and metal ions.

LigandMPNN extends the ProteinMPNN backbone graph with an atomic context graph encoding nearby non-protein atoms in each residue's local backbone coordinate frame, trained on protein–ligand, nucleic-acid, and metal-bound PDB complexes. Message passing couples side-chain identity choices directly with steric, electrostatic, and polar contacts from the ligand environment, decoding sequences autoregressively over a random permutation $\pi$:

$$\log p_\theta(x \mid X, A) = \sum_{t=1}^{L} \log p_\theta\!\left(x_{\pi(t)} \mid x_{\pi(<t)}, X, A\right),$$

where $X$ denotes backbone coordinates and $A$ denotes the surrounding non-protein atomic context features.

In enzyme discovery and engineering, LigandMPNN enables active-site redesign around bound substrates, inhibitors, or cofactors, metal-binding site and coordination-shell tuning, optimization of ligand-pocket packing and selectivity, and library generation while holding catalytic residues fixed.

**In ZymeKit:** The standalone wrapper runs local inference with the `LigandMPNN v_32_010_25` checkpoint given a protein–ligand or cofactor `pdb_path`, optional `chains`, `fixed_residues`, `num_sequences`, `temperature`, `seed`, and `device`. It returns designed amino-acid sequences together with `overall_confidence` scores and native `seq_recovery`.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus the `source/` modules and `model_params/ligandmpnn_v_32_010_25.pt` from `dauparas/LigandMPNN`.
- **Environment variable**: Set `LIGANDMPNN_DATA` to the LigandMPNN directory containing `source/` and `model_params/`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run ligandmpnn --example
python zymekit.py run ligandmpnn --file tools/protein_engineering/inverse_folding/ligandmpnn/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/inverse_folding/ligandmpnn
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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
- https://doi.org/10.1038/s41592-025-02626-1

**License**: MIT

**Citation**:
```bibtex
@article{dauparas2025atomic,
  title = {Atomic context-conditioned protein sequence design using {LigandMPNN}},
  author = {Dauparas, Justas and Lee, Gyu Rie and Pecoraro, Robert and An, Linna and Anishchenko, Ivan and Glasscock, Cameron and Baker, David},
  journal = {Nature Methods},
  volume = {22},
  number = {4},
  pages = {717--723},
  year = {2025},
  doi = {10.1038/s41592-025-02626-1}
}
```
