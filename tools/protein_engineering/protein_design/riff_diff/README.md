# Riff-Diff

![Riff-Diff Banner](assets/banner.jpg)

**Riff-Diff** is a motif-library and scaffold-conditioning pipeline for de novo enzyme design starting from quantum-mechanical or structural theozymes.

Starting from catalytic residue geometries and bound substrate/transition-state coordinates, Riff-Diff inverts backbone-dependent Dunbrack rotamer libraries onto idealized helical fragments, aligns each side chain onto the target theozyme functional group, filters fragment combinations against steric clashes with the ligand, channel placeholder, and partner fragments, and converts the surviving motif assemblies into RFdiffusion `contigmap.contigs` and `contigmap.inpaint_seq` conditioning specifications alongside Rosetta ligand parameter files.

In enzyme discovery and engineering, Riff-Diff bridges mechanistic active-site specifications (theozymes) and generative protein backbone diffusion by producing clash-free, geometrically faithful multi-fragment catalytic scaffolds ready for downstream RFdiffusion and LigandMPNN design.

**In ZymeKit:** The standalone wrapper runs Riff-Diff's local motif assembly and inverse-rotamer pipeline (`create_fragment_library.py`) on a theozyme PDB (`theozyme_pdb_path` or `theozyme_pdb_text`), catalytic residue list (`theozyme_resnums`), and `ligands`, generating ranked non-clashing motif PDBs, Rosetta ligand `.params` files, and formatted RFdiffusion scaffold `contigmap.contigs` / `contigmap.inpaint_seq` specifications.

## Installation & Model Weights

- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: `requirements.txt` (`protflow`, `biopython`, `openbabel-wheel`, `pandas`, `numpy`, `scipy`, `matplotlib`, `pyyaml`).
- **Environment variable**: Set `RIFF_DIFF_DATA` to the directory containing `create_fragment_library.py` and `database/`. No separate neural checkpoint download is required for local helical motif assembly; the optional PDB fragment database (`fraglib_noscore.pkl`) is only needed when database fragment picking is enabled.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify riff_diff
python zymekit.py run riff_diff --example
python zymekit.py run riff_diff --file tools/protein_engineering/protein_design/riff_diff/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["top_paths"][0]["rfdiffusion_contigs"])
```

```bash
cd tools/protein_engineering/protein_design/riff_diff
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `theozyme_resnums` | `array` | Yes | — | Catalytic residue identifiers with chain prefix (e.g., `["A1083", "A1051"]`). |
| `ligands` | `array` | Yes | — | Ligand residue identifiers with chain prefix (e.g., `["A5001"]`). |
| `theozyme_pdb_path` | `string \| null` | No | `null` | Path to the input theozyme PDB file. |
| `theozyme_pdb_text` | `string \| null` | No | `null` | Inline PDB string (alternative to `theozyme_pdb_path`). |
| `covalent_bonds` | `object \| null` | No | `null` | Optional mapping of residue ID to covalent bond spec (e.g., `{"A1083": "NZ:A5001-C13"}`). |
| `add_equivalent_func_groups` | `boolean` | No | `false` | Allow ASP/GLU, ASN/GLN, and VAL/ILE substitutions. |
| `rotamer_positions` | `string \| array` | No | `"auto"` | Fragment positions for rotamer insertion (`"auto"` or 1-based indices in `1..7`). |
| `max_frags_per_residue` | `integer` | No | `8` | Maximum non-clashing fragments kept per catalytic residue (`1..50`). |
| `max_top_out` | `integer` | No | `10` | Maximum top-ranked motif paths to return (`1..50`). |
| `max_paths_per_ensemble` | `integer` | No | `1` | Maximum chain orderings kept per ensemble (`1..24`). |
| `rmsd_cutoff` | `number` | No | `0.5` | Minimum heavy-atom RMSD diversity cutoff (Å) between fragments. |
| `prob_cutoff` | `number` | No | `0.05` | Minimum Dunbrack rotamer probability threshold. |
| `rot_lig_clash_vdw_multiplier` | `number` | No | `0.7` | Van der Waals clash multiplier between rotamer sidechain and ligand. |
| `total_length` | `integer` | No | `150` | Target scaffold length (residues) for RFdiffusion contig formatting. |
| `flanker_length` | `integer` | No | `20` | Terminal flanking length (residues) for RFdiffusion contig formatting. |
| `flanking` | `string` | No | `"split"` | Flanking placement (`"split"`, `"nterm"`, or `"cterm"`). |
| `cpus` | `integer` | No | `4` | Local CPU workers for pairwise clash filtering (`1..16`). |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Identifier `"Riff-Diff (create_fragment_library)"`. |
| `execution_mode` | `string` | Execution mode `"local_motif_library_and_rfdiffusion_contigs"`. |
| `source_pdb` | `string` | Source theozyme PDB name or `"inline_pdb_text"`. |
| `theozyme_resnums` | `array` | Normalized catalytic residue list. |
| `ligands` | `array` | Normalized ligand residue list. |
| `num_selected_paths` | `integer` | Total valid motif paths produced by assembly. |
| `top_paths` | `array` | Ranked motif assembly entries with scores, PDB text, and RFdiffusion contigs. |
| `ligand_params_generated` | `boolean` | Whether Rosetta `.params` generation succeeded via OpenBabel. |
| `ligand_params_text` | `string \| null` | Generated Rosetta `.params` content when available. |

## Limitations & Troubleshooting

- Runs CPU-only local motif library assembly and RFdiffusion contig generation; full end-to-end diffusion + LigandMPNN + ESMFold screening (`structure_generation.py`) requires separate downstream tool installations.
- If no surviving motif ensembles pass clash filtering, lower `rot_lig_clash_vdw_multiplier` (e.g., `0.6`) or increase `max_frags_per_residue`.
- Covalent attachments should be specified via `covalent_bonds` so the bonded sidechain-ligand atoms are excluded from steric clash rejection.

## Sources & Citation

**Source**:
- https://github.com/mabr3112/riff_diff_protflow
- https://github.com/mabr3112/ProtFlow

**License**: MIT

**Citation**:
```bibtex
@article{braun2025riffdiff,
  title = {Computational design of highly active de novo enzymes using Riff-Diff},
  author = {Braun, Markus and Tripp, Adrian and Chica, Matthew and Oberdorfer, Gustav},
  journal = {bioRxiv},
  year = {2025},
  doi = {10.1101/2025.05.28.656534}
}
```
