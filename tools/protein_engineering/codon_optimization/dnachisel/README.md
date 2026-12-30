# DNA Chisel

![DNA Chisel Banner](assets/banner.jpg)

**DNA Chisel** is a constraint-based DNA sequence optimization engine for host-specific codon optimization and synthesis-ready gene design.

Given a target protein sequence and expression host, DNA Chisel solves a multi-constraint discrete optimization problem that preserves exact amino acid translation while eliminating forbidden restriction sites (e.g. Golden Gate `BsaI`/`BsmBI` and cloning enzymes), enforcing sliding-window GC bounds, capping homopolymer runs, and maximizing host codon adaptiveness (CAI).

In enzyme engineering and wet-lab DBTL workflows, DNA Chisel converts designed enzyme variants into order-ready DNA constructs for *Escherichia coli*, *Komagataella phaffii* (*Pichia pastoris*), *Saccharomyces cerevisiae*, *Bacillus subtilis*, and mammalian hosts.

**In ZymeKit:** Executes local DNA Chisel optimization (`api.py` and `schema.json`) using `dnachisel`, `python_codon_tables`, an offline Kazusa *P. pastoris* codon table, and BioPython translation/restriction verification.

## Installation & Model Weights

No pretrained weights are required. Install the Python dependencies into a dedicated Conda environment:

```bash
chmod +x install.sh
./install.sh
./install.sh --check
```

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify dnachisel
python zymekit.py run dnachisel --example
python zymekit.py run dnachisel --file tools/protein_engineering/codon_optimization/dnachisel/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["gc_content"], result["cai_score"], result["translation_identity"])
```

```bash
cd tools/protein_engineering/codon_optimization/dnachisel
python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `protein_sequence` | string | Yes | — | Amino acid sequence (1-letter IUPAC codes; FASTA headers allowed). |
| `host` | string | No | `"e_coli"` | Target expression host (`"e_coli"`, `"p_pastoris"`, `"s_cerevisiae"`, `"b_subtilis"`, `"h_sapiens"`, etc.). |
| `avoid_restriction_sites` | array[string] | No | `["BsaI", "BsmBI", "EcoRI", "BamHI", "XhoI", "NdeI"]` | Restriction enzyme names or raw DNA motifs to remove from both strands. |
| `gc_min` | number | No | `0.40` | Minimum GC fraction in sliding window. |
| `gc_max` | number | No | `0.65` | Maximum GC fraction in sliding window. |
| `gc_window` | integer | No | `50` | Sliding window size (bp) for GC enforcement. |
| `max_homopolymer` | integer | No | `6` | Maximum allowed homopolymer run length. |
| `add_stop_codon` | boolean | No | `true` | Append a host-preferred stop codon at the 3' end. |
| `optimization_method` | string | No | `"use_best_codon"` | DNA Chisel `CodonOptimize` strategy (`"use_best_codon"`, `"match_codon_usage"`, `"harmonize_rca"`). |
| `seed` | integer | No | `42` | Random seed for deterministic optimization. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | string | Toolkit identifier (`"dnachisel"`). |
| `host` | string | Requested host name. |
| `codon_table` | string | Resolved canonical codon table identifier. |
| `protein_length` | integer | Length of input amino acid sequence (excluding stop). |
| `dna_length` | integer | Length of optimized DNA sequence in bp. |
| `optimized_dna` | string | Optimized coding DNA sequence. |
| `translated_protein` | string | Verified translated amino acid sequence. |
| `translation_identity` | number | Sequence identity between input and translated protein (`1.0`). |
| `gc_content` | number | Overall GC fraction of `optimized_dna`. |
| `cai_score` | number | Geometric mean relative codon adaptiveness (CAI) under the host table. |
| `max_homopolymer_found` | integer | Longest homopolymer run present in `optimized_dna`. |
| `avoided_patterns_remaining` | object | Map of each avoided enzyme/motif to remaining occurrences on both strands. |
| `constraints_passed` | boolean | Whether all DNA Chisel constraints passed. |

## Limitations & Troubleshooting

- Runs on CPU in under a second for typical enzyme coding sequences (200–1,000 aa).
- Overly narrow GC bounds (e.g. `gc_min=0.55, gc_max=0.56`) on AT-rich hosts like *S. cerevisiae* or *P. pastoris* can make constraints infeasible; relax `gc_min`/`gc_max` or widen `gc_window`.
- Only standard 20 canonical amino acids are accepted; remove ambiguous `X`/`B`/`Z` residues before optimization.

## Sources & Citation

**Source**:
- https://github.com/Edinburgh-Genome-Foundry/DnaChisel
- https://doi.org/10.1093/bioinformatics/btaa558

**License**: MIT

**Citation**:
```bibtex
@article{zulkower2020dna,
  title = {DNA Chisel, a versatile sequence optimizer},
  author = {Zulkower, Valentin and Rosser, Susan},
  journal = {Bioinformatics},
  year = {2020},
  volume = {36},
  number = {16},
  pages = {4508--4509},
  doi = {10.1093/bioinformatics/btaa558}
}
```
