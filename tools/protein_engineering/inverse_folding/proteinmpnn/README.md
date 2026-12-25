# ProteinMPNN

![ProteinMPNN Banner](assets/banner.jpg)

**ProteinMPNN** is a deep-learning inverse-folding model that designs foldable amino-acid sequences for arbitrary 3D protein backbones, including monomers, homo-oligomers, and multi-chain complexes.

ProteinMPNN represents a protein backbone as a $k$-nearest-neighbor graph built from backbone atom coordinates ($N, C_\alpha, C, O$) and inter-residue distance and orientation features, trained on experimental PDB structures. Its encoder–decoder message-passing network decodes sequences autoregressively over a random permutation $\pi$ so any subset of residues can be held fixed or tied:

$$\log p_\theta(x \mid X) = \sum_{t=1}^{L} \log p_\theta\!\left(x_{\pi(t)} \mid x_{\pi(<t)}, X\right).$$

Sampling at temperature $T > 0$ draws each residue from $p_T(a) \propto \exp(\ell_a / T)$, trading off sequence recovery against candidate diversity.

In enzyme discovery and engineering, ProteinMPNN is widely used to design sequences for de novo backbones from generators such as RFdiffusion, scaffold catalytic motifs while holding active-site residues fixed, improve folding stability and recombinant expression over classical energy-based redesign, and generate diverse variant libraries for screening.

**In ZymeKit:** The standalone wrapper runs local inference with the `ProteinMPNN v_48_020` model given an input `pdb_path`, optional target `chains`, `fixed_residues`, `num_sequences`, `temperature`, `seed`, and `device`. It returns designed amino-acid sequences along with `overall_confidence` scores and `seq_recovery` against the native sequence.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus `source/` (`data_utils.py`, `model_utils.py`) and `model_params/proteinmpnn_v_48_020.pt` from the LigandMPNN/ProteinMPNN distribution.
- **Environment variable**: Set `PROTEINMPNN_DATA` (or `LIGANDMPNN_DATA`).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run proteinmpnn --example
python zymekit.py run proteinmpnn --file tools/protein_engineering/inverse_folding/proteinmpnn/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/inverse_folding/proteinmpnn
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
- Side-chain packing is not performed by this standalone API.
- Multi-chain complexes are joined with `:` in output sequences.
- Ensure `PROTEINMPNN_DATA` or `LIGANDMPNN_DATA` points to valid local weights.

## Sources & Citation

**Source**:
- https://github.com/dauparas/ProteinMPNN
- https://doi.org/10.1126/science.add2187

**License**: MIT

**Citation**:
```bibtex
@article{dauparas2022robust,
  title = {Robust deep learning--based protein sequence design using {ProteinMPNN}},
  author = {Dauparas, Justas and Anishchenko, Ivan and Bennett, Nathaniel and Bai, Hua and Ragotte, Robert J. and Milles, Lukas F. and Wicky, Basile I. M. and Courbet, Alexis and de Haas, Rob J. and Bethel, Neville and others},
  journal = {Science},
  volume = {378},
  number = {6615},
  pages = {49--56},
  year = {2022},
  doi = {10.1126/science.add2187}
}
```
