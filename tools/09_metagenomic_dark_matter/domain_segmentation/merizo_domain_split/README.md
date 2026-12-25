# Merizo Domain Splitter

![Merizo Domain Splitter Banner](assets/banner.jpg)

**Merizo Domain Splitter** partitions multi-domain chimeric metagenomic enzymes into N-terminal signal peptides, accessory domains (such as carbohydrate-binding modules), flexible inter-domain linkers, and isolated primary catalytic core domains from either 3D PDB structures or amino-acid sequences.

When a PDB structure and local Merizo weights are available, the workflow executes Merizo's invariant point attention (IPA) deep-learning network to predict residue-level 3D domain assignments, identifies the largest folded domain as the catalytic core, and slices matching core PDB coordinates and FASTA sequence. When only sequence (with optional per-residue pLDDT scores) is supplied or local Merizo weights are not mounted in `auto` mode, it applies an explicit heuristic combining N-terminal signal-peptide hydrophobicity/cleavage scanning with low-pLDDT ($<65$) or 14-residue PGSTNQ-rich ($\ge 72\%$) linker valley detection:

$$d_{\text{core}} = \arg\max_{d \in \mathcal{D}} |d|, \qquad \mathrm{linker}(i) \iff \left(\mathrm{pLDDT}_i < 65\right) \;\lor\; \left(\frac{1}{14}\sum_{j=i}^{i+13} \mathbf{1}[a_j \in \{\mathrm{P,G,S,T,N,Q}\}] \ge 0.72\right)$$

In metagenomic dark-matter enzyme discovery, secreted environmental enzymes—especially multi-modular GH10/GH11 xylanases carrying C-terminal CBMs and PETases bearing secretion signal peptides or disordered proline/glycine-rich tails—frequently suffer degraded fold-quality metrics and noisy structural alignments when analyzed full-length. Isolating the trimmed catalytic core domain yields cleaner inputs for structural homology search, kinetic property prediction, and active-site geometry auditing.

**In ZymeKit:** The standalone wrapper runs local Merizo 3D inference (`backend_used="merizo_3d"`) when `MERIZO_DOMAIN_SPLIT_DATA` or `MERIZO_DATA` points to a local Merizo directory (`predict.py` and `weights/`), or transparently runs `backend_used="sequence_linker_heuristic"` in `mode="auto"` when 3D structure or weights are absent. Setting `mode="merizo_3d"` without local weights fails honestly with `WEIGHTS_MISSING`. The wrapper emits NDJSON lifecycle events (`VALIDATING`, `READY_TO_EXECUTE`, `EXECUTING`, `EVALUATING`, `SUCCEEDED_FULL`) and writes `core_domain.fasta`, `core_domain.pdb` (when PDB input is supplied), `results.json`, and `events.ndjson` when `output_dir` (`--out`) is provided.

## Installation & Model Weights

- **Check environment**: `bash install.sh --check`
- **Install Python dependencies**: `bash install.sh` or `pip install -r requirements.txt` (`torch>=2.1`, `numpy>=1.24`).
- **Model weights (for `merizo_3d`)**: Clone [psipred/Merizo](https://github.com/psipred/Merizo) with `predict.py` and `weights/weights_part_{0,1,2}.pt` into a local directory and export `MERIZO_DOMAIN_SPLIT_DATA` (or `MERIZO_DATA`):

```bash
export MERIZO_DOMAIN_SPLIT_DATA="/path/to/Merizo"
```

Weights are never downloaded at runtime; `sequence_heuristic` mode runs without external weights.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify merizo_domain_split
python zymekit.py run merizo_domain_split --example
python zymekit.py run merizo_domain_split --file tools/09_metagenomic_dark_matter/domain_segmentation/merizo_domain_split/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["backend_used"], result["core_domain_start"], result["core_domain_end"])
```

```bash
cd tools/09_metagenomic_dark_matter/domain_segmentation/merizo_domain_split
python api.py --file examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `pdb_path` | `string \| null` | Conditional | `null` | Path to a local PDB file (provide at least one of `pdb_path`, `pdb_text`, or `sequence`). |
| `pdb_text` | `string \| null` | Conditional | `null` | Inline PDB coordinate text. |
| `sequence` | `string \| null` | Conditional | `null` | Inline amino-acid sequence (`>= 20` residues) for sequence/pLDDT linker segmentation. |
| `sequence_id` | `string` | No | `"candidate"` | Candidate identifier used in output metadata and `core_domain_fasta`. |
| `chain` | `string` | No | `"A"` | Target PDB chain identifier to parse and segment. |
| `plddt_profile` | `array<number> \| null` | No | `null` | Optional per-residue pLDDT vector matching sequence length; valleys `< 65` indicate flexible linkers in heuristic mode. |
| `mode` | `string` | No | `"auto"` | Segmentation mode: `"auto"`, `"merizo_3d"`, or `"sequence_heuristic"`. |
| `device` | `string` | No | `"auto"` | Execution device for Merizo 3D inference (`"auto"`, `"cpu"`, or `"cuda"`). |
| `output_dir` | `string \| null` | No | `null` | Optional output directory for writing `core_domain.fasta`, `core_domain.pdb` (if PDB supplied), `results.json`, and `events.ndjson`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Fixed tool identifier (`"merizo_domain_split"`). |
| `backend_used` | `string` | Actual backend executed (`"merizo_3d"` or `"sequence_linker_heuristic"`). |
| `sequence_id` | `string` | Candidate sequence identifier. |
| `full_length_aa` | `integer` | Full-length residue count of the selected chain or sequence. |
| `core_domain_start` | `integer` | 1-based start residue index of the primary catalytic core domain. |
| `core_domain_end` | `integer` | 1-based inclusive end residue index of the primary catalytic core domain. |
| `core_domain_length_aa` | `integer` | Residue length of the extracted core domain. |
| `signal_peptide_detected` | `boolean` | Whether an N-terminal signal peptide segment was detected. |
| `domain_count` | `integer` | Total folded domains (catalytic core and accessory domains) identified. |
| `domain_architecture` | `array` | Ordered segment objects (`start`, `end`, `length`, `role`; plus `domain_id`, `pdb_start`, `pdb_end` under `merizo_3d`). |
| `core_domain_sequence` | `string` | Extracted amino-acid sequence of the primary catalytic core domain. |
| `core_domain_fasta` | `string` | FASTA string (`><sequence_id>_core_<start>_<end>`) of the core domain. |
| `core_domain_pdb` | `string \| null` | Sliced PDB coordinate block for the core domain, or `null` when no PDB input was provided. |
| `lifecycle_events` | `array` | Ordered NDJSON stage event objects emitted during execution. |

## Limitations & Troubleshooting

- **Strict 3D Mode:** Running with `mode="merizo_3d"` requires both PDB input and a valid local Merizo directory in `MERIZO_DOMAIN_SPLIT_DATA` or `MERIZO_DATA`; otherwise `INVALID_INPUT` or `WEIGHTS_MISSING` is returned.
- **Chain Parsing:** Ensure `chain` matches a chain ID with `ATOM` records in the first model of the input PDB.
- **Heuristic Assumptions:** `sequence_linker_heuristic` identifies contiguous domains separated by low-pLDDT or PGSTNQ-rich linkers and cannot resolve discontinuous inserted domains without 3D coordinates.

## Sources & Citation

**Source**:
- https://github.com/psipred/Merizo
- https://doi.org/10.1038/s41467-023-43934-4

**License**: GPL-3.0

**Citation**:
```bibtex
@article{Lau2023,
  author = {Lau, Andy M. and Kandathil, Shaun M. and Jones, David T.},
  title = {Merizo: a rapid and accurate protein domain segmentation method using invariant point attention},
  journal = {Nature Communications},
  year = {2023},
  volume = {14},
  pages = {8445},
  doi = {10.1038/s41467-023-43934-4}
}
```
