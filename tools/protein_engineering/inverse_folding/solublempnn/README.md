# SolubleMPNN

![SolubleMPNN Banner](assets/banner.jpg)

**SolubleMPNN** is a solubility-biased inverse-folding model trained exclusively on soluble protein structures to design sequences with improved recombinant expression and aqueous solubility.

SolubleMPNN uses the ProteinMPNN autoregressive graph neural network architecture over backbone atom coordinates ($N, C_\alpha, C, O$), retrained solely on soluble PDB structures with transmembrane proteins excluded. Sequences are decoded over a random permutation $\pi$:

$$\log p_\theta(x \mid X) = \sum_{t=1}^{L} \log p_\theta\!\left(x_{\pi(t)} \mid x_{\pi(<t)}, X\right).$$

Restricting training to soluble folds biases the learned conditional distributions toward polar and charged solvent-exposed residues, reducing surface hydrophobic patches while preserving structural fidelity.

In enzyme discovery and engineering, SolubleMPNN is used to solubilize membrane-derived or aggregation-prone enzymes for biochemical characterization, improve recombinant soluble expression yields in *E. coli*, and redesign solvent-exposed surfaces while preserving buried catalytic cores.

**In ZymeKit:** The standalone wrapper runs local inference with the `SolubleMPNN v_48_020` checkpoint given an input `pdb_path`, optional target `chains`, `fixed_residues`, `num_sequences`, `temperature`, `seed`, and `device`. It returns soluble-biased designed sequences along with `overall_confidence` scores and native `seq_recovery`.

## Installation & Model Weights
- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` plus `source/` and `model_params/solublempnn_v_48_020.pt` from the LigandMPNN/ProteinMPNN distribution.
- **Environment variable**: Set `SOLUBLEMPNN_DATA` (or `LIGANDMPNN_DATA`).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run solublempnn --example
python zymekit.py run solublempnn --file tools/protein_engineering/inverse_folding/solublempnn/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/inverse_folding/solublempnn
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
- Not intended for designing transmembrane helices.
- Side-chain packing is not performed by this standalone API.
- Requires local `SOLUBLEMPNN_DATA` or `LIGANDMPNN_DATA`.

## Sources & Citation

**Source**:
- https://github.com/dauparas/LigandMPNN
- https://doi.org/10.1038/s41586-024-07601-y

**License**: MIT

**Citation**:
```bibtex
@article{goverde2024computational,
  title = {Computational design of soluble and functional membrane protein analogues},
  author = {Goverde, Casper A. and Pacesa, Martin and Goldbach, Nicolas and Dornfeld, Lars J. and Balbi, Petra E. M. and Georgeon, Sandrine and Rosset, St{\'e}phane and Kapoor, Srajan and Choudhury, Jagrity and Dauparas, Justas and Schellhaas, Christian and Kozlov, Simon and Baker, David and Ovchinnikov, Sergey and Vecchio, Alex J. and Correia, Bruno E.},
  journal = {Nature},
  volume = {631},
  number = {8020},
  pages = {449--458},
  year = {2024},
  doi = {10.1038/s41586-024-07601-y}
}
```
