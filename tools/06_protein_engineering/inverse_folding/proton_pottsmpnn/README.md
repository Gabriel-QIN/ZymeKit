# Proton-PottsMPNN

![Proton-PottsMPNN Banner](assets/banner.jpg)

**Proton-PottsMPNN** is an energy-based inverse-folding model with explicit protonation-state modeling for designing pH-switchable protein binders and annotating titratable residue microstates on 3D structures.

Proton-PottsMPNN extends [PottsMPNN](https://github.com/KeatingLab/PottsMPNN) with a 30-token `v6` alphabet that distinguishes protonated and deprotonated microstates (`HIS-P`/`HIS-S`, `ASP-P`/`ASP-D`, `GLU-P`/`GLU-D`) rather than treating titratable residues as static canonical types. During structure featurization, HBPLUS extracts local hydrogen-bond geometry and a FLAML labeller assigns initial protonation states; for pH-conditioned redesign, `PottsMPNNPHEngine` runs Potts-head block descent minimizing the combined stability and selective protonation objective:

$$O = (1 - \lambda)\,\mathrm{zscore}(H_{\mathrm{stab}}) + \lambda\,\mathrm{zscore}\!\left(\sum_{i \in \text{centres}} (e_{P,i} - e_{D,i})\right)$$

Tuning $\lambda$ directly trades off global Potts fold stability against the energetic preference for target protonated states at pinned centers.

In enzyme discovery and engineering, Proton-PottsMPNN supports designing pH-sensitive protein binders by pinning protonated centers and redesigning coupled neighboring residues, annotating titratable residue microstates across 3D protein structures, and exploring stability–selectivity trade-offs in electrostatically sensitive active sites and interfaces.

**In ZymeKit:** The standalone wrapper runs either `design_ph` or `label` mode on an input complex or monomer `pdb_path` with configurable `binder_chain`, `combined_lambda`, `center_types`, `block_size`, `temperature`, `neighbour_k`, `max_mutations`, and `seed`. It returns designed binder sequences with Potts energy terms (`designs`) or per-residue protonation tokens (`labels`), and returns `BACKEND_UNAVAILABLE` if Python 3.12 dependencies, the checkpoint, or HBPLUS are missing.

## Installation & Model Weights
The official original repository is cloned to `data/protein_engineering/inverse_folding/proton_pottsmpnn/upstream/` and already bundles the trained checkpoint:
- `upstream/checkpoints/potts_v6_afdb_edge_his0.3_acid0.06/epoch-0125.ckpt` (21 MB)

Environment requirements:
- **Python 3.12** (`>=3.12,<3.13` pinned by original `mpnn`/`foundry`)
- Original `foundry` editable package + `requirements.txt` (`atomworks[ml]>=2.1.1,<3`, `pandas>=2.1,<3`, `flaml>=2.6`, `xgboost>=2.1`, `lightgbm>=4.6`, `scikit-learn>=1.8,<1.9`)
- External **HBPLUS** C binary exported via `export HBPLUS_PATH=/absolute/path/to/hbplus`

Check readiness with:

```bash
./install.sh --check
```

Optional environment variables:
- `PROTON_POTTSMPNN_DATA`: override default data directory (`data/protein_engineering/inverse_folding/proton_pottsmpnn`)
- `PROTON_POTTSMPNN_CKPT`: override path to `epoch-0125.ckpt`
- `HBPLUS_PATH`: path to the executable `hbplus` binary

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run proton_pottsmpnn --example
python zymekit.py run proton_pottsmpnn --file tools/protein_engineering/inverse_folding/proton_pottsmpnn/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/inverse_folding/proton_pottsmpnn
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string` | yes | — | Path to input complex or monomer PDB file. |
| `binder_chain` | `string` | no | `"A"` | Chain ID of the binder to redesign. |
| `mode` | `string` | no | `"design_ph"` | `"design_ph"` or `"label"`. |
| `combined_lambda` | `number` | no | `0.3` | Trade-off between Potts stability (0) and selectivity (1). |
| `center_types` | `array[string]` | no | `["HIS-P","ASP-P","GLU-P"]` | Protonated centre tokens to place. |
| `block_size` | `integer` | no | `3` | Block size for Potts-head block descent. |
| `temperature` | `number` | no | `0.05` | Sampling temperature for block descent. |
| `neighbour_k` | `integer` | no | `16` | Number of coupled neighbours per centre. |
| `max_mutations` | `integer` | no | `20` | Maximum mutations allowed on the binder. |
| `seed` | `integer` | no | `0` | Random seed for reproducibility. |
| `checkpoint_path` | `string\|null` | no | `null` | Override path to `epoch-0125.ckpt`. |
| `data_dir` | `string\|null` | no | `null` | Override `PROTON_POTTSMPNN_DATA`. |
| `output_dir` | `string\|null` | no | `null` | Optional directory to save JSON output. |

| Output Field | Type | Description |
|---|---|---|
| `status` | `string` | `"OK"`, `"BACKEND_UNAVAILABLE"`, or `"ERROR"`. |
| `tool_id` | `string` | Always `"proton_pottsmpnn"`. |
| `mode` | `string` | Executed mode (`"design_ph"` or `"label"`). |
| `designs` | `array` | Design rows returned by `PottsMPNNPHEngine` (`design_ph`). |
| `labels` | `array` | Per-residue protonation tokens (`label`). |
| `blockers` | `array[string]` | Missing prerequisites when `status == "BACKEND_UNAVAILABLE"`. |

## Limitations & Troubleshooting
- **Python 3.11 (`zymeforge`)**: The shared `zymeforge` environment is Python 3.11.17 and lacks `flaml`, `atomworks`, `foundry`, `mpnn`, and `lightgbm`; `xgboost` also fails with `CXXABI_1.3.15` mismatch against `/lib/x86_64-linux-gnu/libstdc++.so.6`. Use a dedicated Python 3.12 environment (original `./install.sh`).
- **HBPLUS**: `prepare_potts_input` shells out to HBPLUS for both `label` and `design_ph`. If `HBPLUS_PATH` is unset or missing, `api.run()` returns `BACKEND_UNAVAILABLE` honestly without faking outputs.
- **RF3 folding**: Optional structural folding via RF3 requires a separate 3.04 GB checkpoint (`RF3_CKPT`) and a GPU; it is not bundled here.

## Sources & Citation

**Source**:
- https://github.com/christian-creator/ProtonPottsMPNN

**License**: MIT

**Citation**:
```bibtex
@misc{jacobsen2026protonpottsmpnn,
  title = {pH-sensitive binder design with {Proton-PottsMPNN}},
  author = {Jacobsen, Christian P. and others},
  year = {2026},
  url = {https://github.com/christian-creator/ProtonPottsMPNN}
}
```
