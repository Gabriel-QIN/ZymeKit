# ThermoMPNN

![ThermoMPNN Banner](assets/banner.jpg)

**ThermoMPNN** is a transfer-learned graph neural network that predicts single-mutation thermodynamic stability changes ($\Delta\Delta G$, in kcal/mol) directly from 3D protein structures.

ThermoMPNN freezes a pretrained ProteinMPNN backbone encoder to extract geometry-aware residue embeddings $h_i$ capturing local packing and secondary structure, then trains a lightweight transfer-learning MLP and attention head on the Mega-scale cDNA proteolysis dataset to combine $h_i$ with wild-type and mutant amino-acid embeddings:

$$\Delta\Delta G(i, a_{\mathrm{wt}} \to a_{\mathrm{mut}}) = f_\phi\!\left(h_i, e_{\mathrm{wt}}, e_{\mathrm{mut}}\right)\quad [\mathrm{kcal/mol}].$$

By transferring structural representations from inverse folding into stability regression, it achieves fast neural inference while accurately distinguishing destabilizing substitutions from rare stabilizing mutations.

In enzyme discovery and engineering, ThermoMPNN enables rapid thermostability engineering of enzymes and protein scaffolds, filtering of destabilizing point mutations in computationally designed variants, and fast site-saturation stability scanning across a target protein chain.

**In ZymeKit:** The standalone wrapper runs local inference with the `thermoMPNN_default.pt` checkpoint given an input `pdb_path`, target `chain` (default `"A"`), a list of 1-indexed single-site `mutations`, and a compute `device`. It returns predicted $\Delta\Delta G$ values in kcal/mol under the convention where positive values are destabilizing and negative values are stabilizing.

## Installation & Model Weights
- **Conda environment**: `zymeforge` (`/path/to/local_env`), providing `torch 2.11.0`, `pytorch_lightning 2.5.0`, `omegaconf 2.3.1`, and `Bio 1.84`.
- **Original source**: `data/protein_engineering/mutation_effects/thermompnn/dependencies/ThermoMPNN`.
- **Model weights**: `data/protein_engineering/mutation_effects/thermompnn/assets/thermoMPNN_default.pt` (38.9 MB).
- **Environment variable**: Set `THERMOMPNN_DATA` to override the directory containing `assets/` and `dependencies/`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run thermompnn --example
python zymekit.py run thermompnn --file tools/protein_engineering/mutation_effects/thermompnn/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/mutation_effects/thermompnn
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string` | Yes | — | Path to an input PDB structure file. |
| `chain` | `string` | No | `A` | Chain identifier in the PDB structure. |
| `mutations` | `array` | Yes | — | List of 1-indexed point mutations in WT<pos>MUT format (e.g. ['M1A', 'Q2K']). |
| `device` | `string` | No | `cpu` | Execution device. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured JSON result returned by `api.run(...)`; see `api.py` and `example.ipynb`. |

## Limitations & Troubleshooting
- Runs efficiently on both CPU and CUDA.
- Predicts single-point mutations on a single chain; does not explicitly model ligands or cofactors.
- Uses the Mega-scale/ThermoMPNN sign convention (positive = destabilizing, negative = stabilizing).

## Sources & Citation

**Source**:
- https://github.com/Kuhlman-Lab/ThermoMPNN
- https://doi.org/10.1073/pnas.2314853121

**License**: MIT

**Citation**:
```bibtex
@article{dieckhaus2024transfer,
  title = {Transfer learning to leverage larger datasets for improved prediction of protein stability changes},
  author = {Dieckhaus, Henry and Brocidiacono, Michael and Randolph, Nicholas Z. and Kuhlman, Brian},
  journal = {Proceedings of the National Academy of Sciences},
  volume = {121},
  number = {6},
  pages = {e2314853121},
  year = {2024},
  doi = {10.1073/pnas.2314853121}
}
```
