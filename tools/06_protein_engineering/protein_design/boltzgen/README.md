# BoltzGen

![BoltzGen Banner](assets/banner.jpg)

**BoltzGen** is an all-atom generative diffusion pipeline for designing de novo protein, peptide, nanobody, antibody CDR, and small-molecule binders directly from a declarative YAML target specification.

BoltzGen unifies all-atom diffusion generation, inverse folding, independent refolding, and diversity-optimized filtering in four sequential stages: it generates candidate binder–target complexes (`.cif` and `.npz`) from the specification, designs amino-acid sequences with SolubleMPNN (or BoltzIF for `protein-small_molecule`), refolds and analyzes complexes using ESMFold2 or Boltz-2, and selects a ranked final subset of size `budget` balancing normalized structural quality with sequence and fold diversity.

In enzyme discovery and engineering, BoltzGen supports de novo protein and peptide binder design against macromolecular targets (`protein-anything`, `peptide-anything`), small-molecule pocket and binder design with affinity-aware scoring (`protein-small_molecule`), and nanobody or antibody CDR design against target epitopes (`nanobody-anything`, `antibody-anything`).

**In ZymeKit:** The standalone wrapper runs `boltzgen` in an isolated working directory from either an inline `design_spec_yaml` string or a `design_spec` YAML file with selectable `protocol`, `num_designs`, `budget`, `steps` (defaulting to `["design", "inverse_folding"]` for CUDA 12.x and CPU compatibility), `sampling_steps`, `recycling_steps`, `reuse`, `out_dir`, `cache_dir`, and `device` (`cpu`, `cuda`, `auto`). It returns the generated mmCIF structure (`cif`), `residue_count`, `design_count`, `designs`, optional `metrics_csv`, `output_dir`, and resolved `command`.

## Installation & Model Weights
- **Original checkout**: Cloned into `data/protein_engineering/protein_design/boltzgen/upstream/` (version `0.3.2`).
- **Isolated Conda environment**: Python 3.12 with `boltzgen` installed in editable mode and PyTorch matched to the host CUDA driver (for CUDA 12.6 hosts, install PyTorch from the `cu126` index).
- **Environment check**:
  ```bash
  ./install.sh --check
  python3 api.py --check
  ```
- **Model weights download**: Fetch all 7 official artifacts (`boltzgen1_diverse.ckpt`, `boltzgen1_adherence.ckpt`, `boltzgen1_ifold.ckpt`, `boltz2_conf_final.ckpt`, `boltz2_aff.ckpt`, `mols.zip`, and `solublempnn_v_48_020.pt`):
  ```bash
  boltzgen download all --cache /path/to/BoltzGen
  ```
  Register `python`, `cuda_python`, `bin`, and `assets` (pointing to `/path/to/BoltzGen`, exported as `BOLTZGEN_DATA`) in `local.json`.
- **Install command** (creates a dedicated `boltzgen` Conda env and installs from the local clone via proxy):
  ```bash
  ./install.sh
  ```

## Quickstart

Run via the unified CLI or Python API:

```bash
python zymekit.py run boltzgen --example --device auto
python zymekit.py run boltzgen --file tools/protein_engineering/protein_design/boltzgen/examples/request.json
```

Standalone execution from this toolkit directory:

```bash
cd tools/protein_engineering/protein_design/boltzgen
BOLTZGEN_DATA=/path/to/BoltzGen python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs
| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `design_spec_yaml` | `string` | One of YAML/path | — | Inline BoltzGen design specification YAML text. |
| `design_spec` | `string` | One of YAML/path | — | Path to a BoltzGen design specification YAML file. |
| `protocol` | `string` | No | `protein-anything` | One of `protein-anything`, `peptide-anything`, `protein-small_molecule`, `nanobody-anything`, `antibody-anything`, `protein-redesign`. |
| `num_designs` | `integer` | No | `1` | Number of intermediate diffusion designs to generate (1–100). |
| `budget` | `integer` | No | `1` | Number of final diversity-optimized designs to select (1–100). |
| `steps` | `array[string]` | No | `["design", "inverse_folding"]` | Subset of pipeline steps to run (`design`, `inverse_folding`, `design_folding`, `folding`, `affinity`, `esmfold2_scoring`, `analysis`, `filtering`). |
| `sampling_steps` | `integer` | No | — | Optional diffusion sampling step override for design/folding steps (5–500). |
| `recycling_steps` | `integer` | No | — | Optional pairformer recycling step override (1–10). |
| `reuse` | `boolean` | No | `false` | Reuse existing intermediate results in `out_dir`. |
| `out_dir` | `string` | No | — | Optional output directory; defaults to a managed temp directory. |
| `cache_dir` | `string` | No | — | Optional weights cache directory; defaults to `$BOLTZGEN_CACHE` / `$BOLTZGEN_DATA`. |
| `device` | `string` | No | `auto` | Compute device (`cpu`, `cuda`, or `auto`). |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Model identifier (`BoltzGen (v0.3.2)`). |
| `protocol` | `string` | Executed BoltzGen protocol. |
| `device` | `string` | Resolved execution device (`cpu` or `cuda`). |
| `steps` | `array[string]` | Executed pipeline steps. |
| `num_designs` | `integer` | Requested diffusion design count. |
| `budget` | `integer` | Final selection budget. |
| `design_count` | `integer` | Number of generated `.cif` design files returned. |
| `residue_count` | `integer` | Residue count in the primary generated mmCIF structure. |
| `cif` | `string` | Full mmCIF text of the primary generated design. |
| `designs` | `array[object]` | Per-design metadata (`path`, `filename`, `residue_count`, `cif_preview`). |
| `metrics_csv` | `string \| null` | Path to `final_designs_metrics_*.csv` when filtering ran. |
| `output_dir` | `string` | Output directory used for the run. |
| `command` | `array[string]` | Executed `boltzgen run ...` command. |

## Limitations & Troubleshooting
- **CUDA driver note (`esmfold2_scoring`)**: The optional `esmfold2_scoring` stage spawns a separate ESMFold2 environment requiring a CUDA 13 driver and ~33 GB runtime download. On CUDA 12.x hosts, run with `steps: ["design", "inverse_folding"]` (default) or add `"folding"` / `"affinity"` (for `protein-small_molecule`), all of which run natively with the downloaded checkpoints under `HF_HUB_OFFLINE=1`.
- **Do not confuse with Boltz-2**: Local `boltz2_conf.ckpt` and `boltz2_aff.ckpt` files from Boltz-2 standalone caches do not include `boltzgen1_diverse.ckpt`, `boltzgen1_adherence.ckpt`, `boltzgen1_ifold.ckpt`, `solublempnn_v_48_020.pt`, or BoltzGen `mols.zip`.

## Sources & Citation

**Source**:
- https://github.com/HannesStark/boltzgen
- https://doi.org/10.1101/2025.11.20.689494
- https://huggingface.co/boltzgen/boltzgen-1

**License**: MIT

**Citation**:
```bibtex
@article{stark2025boltzgen,
  author = {Stark, Hannes and Faltings, Felix and Choi, MinGyu and Xie, Yuxin and Hur, Eunsu and O{\textquoteright}Donnell, Timothy John and Bushuiev, Anton and U{\c c}ar, Talip and Passaro, Saro and Mao, Weian and Reveiz, Mateo and Bushuiev, Roman and Pluskal, Tom{\'a}{\v s} and Sivic, Josef and Kreis, Karsten and Vahdat, Arash and Ray, Shamayeeta and Goldstein, Jonathan T. and Savinov, Andrew and Hambalek, Jacob A. and Gupta, Anshika and Taquiri-Diaz, Diego A. and Zhang, Yaotian and Hatstat, A. Katherine and Arada, Angelika and Kim, Nam Hyeong and Tackie-Yarboi, Ethel and Boselli, Dylan and Schnaider, Lee and Liu, Chang C. and Li, Gene-Wei and Hnisz, Denes and Sabatini, David M. and DeGrado, William F. and Wohlwend, Jeremy and Corso, Gabriele and Barzilay, Regina and Jaakkola, Tommi},
  title = {BoltzGen: Toward Universal Binder Design},
  year = {2025},
  doi = {10.1101/2025.11.20.689494},
  journal = {bioRxiv}
}
```
