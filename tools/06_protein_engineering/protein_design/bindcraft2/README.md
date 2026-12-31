# BindCraft2

![BindCraft2 Banner](assets/banner.jpg)

**BindCraft2** is an automated de novo protein, peptide, and scaffolded binder design pipeline that generates ranked binder–target complexes against specified protein targets and binding epitopes.

BindCraft2 resolves a baseline core profile (`settings/core/default.json`), optional modality and property presets, target definitions, and campaign overrides into a unified configuration, then runs a three-stage computational loop: optimizing binder backbones and sequences via AlphaFold 2 gradient hallucination, redesigning candidate sequences with ProteinMPNN, and refolding and filtering complexes with AlphaFold 2 models. Accepted complexes are written to `3_Ranked/!_Ranked.csv` and ranked by `i_pDAE`, a distance-masked interface confidence metric that prioritizes well-packed binding interfaces.

In enzyme discovery and engineering, BindCraft2 supports de novo miniprotein binder design against target chains and hotspot epitopes, scaffolded antibody and repeat-protein engineering (`VHH`, `ARP`, `scFv`, `Fab`), linear and cyclic peptide inhibitor design, and multitarget, detargeting, or conformational (`induced_fit`, `fold_switch`) campaigns.

**In ZymeKit:** The standalone wrapper builds a campaign configuration from `target`, custom `targets`, or `target_pdb`/`target_chain`/`target_hotspot_residues` alongside `modality`, `binder_lengths`, `number_of_final_designs`, and optional property flags, and executes the local `bindcraft` CLI. It returns `project_folder`, `campaign_config`, `n_designs_accepted`, `ranked_csv`, and ranked mmCIF `structure_path` entries, or reports `BACKEND_UNAVAILABLE` if the CLI environment or AlphaFold 2 weights are not installed.

## Installation & Model Weights
- Original checkout: `data/protein_engineering/protein_design/bindcraft2/upstream/` (cloned from `https://github.com/PacesaLab/BindCraft2`).
- Check local availability without installing or loading models:
  ```bash
  ./install.sh --check
  python3 api.py --check
  ```
- Install BindCraft2 (requires Python `>=3.12`; GPU with CUDA 12/13 or ROCm recommended):
  ```bash
  HTTPS_PROXY=http://127.0.0.1:7898 HTTP_PROXY=http://127.0.0.1:7898 ./install.sh
  ```
- Environment overrides:
  - `BINDCRAFT2_HOME`: override original repository path.
  - `BINDCRAFT2_ENV`: override virtual/Conda environment directory containing `bin/bindcraft`.
  - `BINDCRAFT2_BIN`: override path to the `bindcraft` executable directly.
  - `BINDCRAFT2_AF2_PARAMS`: override directory containing AlphaFold 2 `params_*.npz` checkpoints.
- Model weights:
  - ProteinMPNN weights are bundled with the original package (`bindcraft/weights/proteinmpnn/*/*.npz`).
  - AlphaFold 2 parameters (~5.3 GB) are resolved from `BINDCRAFT2_AF2_PARAMS` or `bindcraft/weights/alphafold/` (can be symlinked from an existing local ColabFold/AlphaFold2 `params` directory to avoid re-downloading).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run bindcraft2 --example
python zymekit.py run bindcraft2 --file tools/protein_engineering/protein_design/bindcraft2/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/protein_design/bindcraft2
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `target` | `string \| array` | No* | — | Shipped BindCraft2 target preset (e.g. `hPDL1`) or list of targets. |
| `targets` | `array` | No* | — | Custom target entries (`target_path`, `chains`, `hotspots`, `coldspots`, `objective`). |
| `target_pdb` | `string` | No* | — | Convenience alias for a single custom target PDB/mmCIF/FASTA path. |
| `target_chain` | `string` | No | `"A"` | Chain ID(s) on `target_pdb`. |
| `target_hotspot_residues` | `string \| null` | No | `null` | Hotspot residue numbers (e.g. `"54,56,66-70"`). |
| `modality` | `string` | No | `"binder"` | Design modality preset (`binder`, `VHH`, `ARP`, `peptide`, `cyclic_peptide`, etc.). |
| `binder_lengths` | `[int, int]` | No | `[60, 100]` | Inclusive `[min, max]` length range for de novo binders. |
| `binder_name` | `string` | No | `"bindcraft2_design"` | Campaign name prefix. |
| `number_of_final_designs` | `integer` | No | `1` | Number of accepted final designs to produce. |
| `project_folder` | `string` | No | temp dir | Campaign output directory. |
| `core` | `string \| null` | No | `null` | Optional core profile (e.g. `"benchmark"`). |
| `forced_targeting` … `large_complex` | `boolean` | No | `false` | Optional BindCraft2 property flags. |
| `settings_overrides` | `object` | No | `{}` | Extra `key=value` pairs passed via `--set`. |
| `timeout_seconds` | `integer` | No | `14400` | Subprocess timeout in seconds. |

\*Provide one of `target`, `targets`, or `target_pdb`.

| Output Field | Type | Description |
|---|---|---|
| `ok` | `boolean` | `true` on success, `false` on error. |
| `tool` | `string` | Always `"bindcraft2"`. |
| `project_folder` | `string` | Resolved output directory. |
| `campaign_config` | `string` | Path to the written `campaign_request.json`. |
| `command` | `string[]` | Exact `bindcraft design ...` command executed. |
| `n_designs_accepted` | `integer` | Number of rows parsed from `3_Ranked/!_Ranked.csv`. |
| `designs` | `array` | Ranked design rows with `structure_path` when the `.cif` exists. |
| `ranked_csv` | `string` | Path to `3_Ranked/!_Ranked.csv`. |
| `error` | `object` | Structured error (`code`, `message`, optional `details`) when `ok` is `false`. |

## Limitations & Troubleshooting
- **GPU requirement**: BindCraft2 requires a CUDA GPU (`device="cuda"` or `"auto"`); CPU-only execution is rejected with `BACKEND_UNAVAILABLE`.
- **No remote fallback**: A missing backend fails honestly with `BACKEND_UNAVAILABLE` and never triggers remote execution.
- **Hardware & runtime**: GPU (e.g. NVIDIA A100) is strongly recommended; full binder design campaigns can take from tens of minutes to hours depending on target size and `number_of_final_designs`. The bundled `examples/request.json` runs a short 1-trajectory peptide campaign against `hPDL1` for fast verification.

## Sources & Citation

**Source**:
- https://github.com/PacesaLab/BindCraft2
- https://doi.org/10.5281/zenodo.24438235

**License**: BindCraft2 Source-Available License (Hosting-Restricted)

**Citation**:
```bibtex
@software{tredese2026bindcraft2,
  author = {Tredese, L. and M{\"a}eots, M.-E. and Chernova, E. and Derni{\v{c}}, J. and Sch{\"a}rrer, T. and Pacesa, M.},
  title = {BindCraft2},
  year = {2026},
  publisher = {Zenodo},
  doi = {10.5281/zenodo.24438235},
  url = {https://github.com/PacesaLab/BindCraft2}
}
```
