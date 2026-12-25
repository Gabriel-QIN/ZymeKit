# GEMME

![GEMME Banner](assets/banner.jpg)

**GEMME** (Global Epistatic Model for Predicting Mutational Effects) predicts the functional effects of single-site and combinatorial amino-acid substitutions directly from multiple sequence alignments (MSAs) without requiring experimental training data.

GEMME combines evolutionary conservation traces computed from Joint Evolutionary Trees (JET2) with a global epistatic distance model (`evol_epi`) that quantifies the minimal evolutionary distance in the MSA needed to accommodate a mutation across the entire sequence context, together with an independent site-frequency log-odds model (`evol_ind`) into a combined mutational effect score (`evol_combi`). Values near 0 correspond to tolerated or neutral substitutions, whereas increasingly negative values indicate stronger deleterious evolutionary constraints.

In enzyme discovery and engineering, GEMME rapidly prioritizes beneficial or neutral single and multi-site variants across full deep mutational scanning landscapes, filters deleterious active-site perturbations, and highlights evolutionarily coupled positions in catalytic pockets.

**In ZymeKit:** The standalone wrapper runs the official JET2 (`jet.JET`) + GEMME (`computePred.R`) pipeline locally on a user-supplied MSA (`msa_path` or `msa_fasta`), supporting both targeted single/combinatorial `mutations` and `full_landscape` (`mutations=None`) scans while returning `evol_combi`, `evol_epi`, `evol_ind`, and per-position JET/entropy conservation metrics.

## Installation & Model Weights

- **Check environment & assets**: `bash install.sh --check`
- **Dependencies**: OpenJDK (`java`), R (`seqinr`, `RColorBrewer`), MUSCLE v3.8 (`muscle`), and `requirements.txt` (`numpy`, `pandas`, `matplotlib`, `jsonschema`).
- **Environment variable**: Set `GEMME_DATA` to the directory containing `GEMME/` and `JET2/`. No pretrained neural checkpoints are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify gemme
python zymekit.py run gemme --example
python zymekit.py run gemme --file tools/protein_engineering/mutation_effects/gemme/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["predictions"])
```

```bash
cd tools/protein_engineering/mutation_effects/gemme
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `msa_path` | `string \| null` | No | `null` | Path to aligned FASTA file (first sequence must be the ungapped query). |
| `msa_fasta` | `string \| null` | No | `null` | Inline MSA FASTA alignment string (alternative to `msa_path`). |
| `mutations` | `array \| null` | No | `null` | List of single-site (`"S45G"`) or combinatorial (`"S45G,I70V"`) mutations; `null` returns the full single-site landscape. |
| `n_iter` | `integer` | No | `1` | Number of JET evolutionary tree iterations (`1..10`). |
| `max_seqs` | `integer` | No | `20000` | Maximum number of aligned sequences passed to JET conservation calculation (`10..50000`). |

| Output Field | Type | Description |
|---|---|---|
| `model` | `string` | Identifier `"GEMME (JET2 + Global Epistasis)"`. |
| `mode` | `string` | `"selected_mutations"` or `"full_landscape"`. |
| `query_id` | `string` | Identifier extracted from the first FASTA header. |
| `sequence_length` | `integer` | Ungapped query sequence length. |
| `msa_depth` | `integer` | Number of aligned sequences in the input MSA. |
| `n_iter` | `integer` | Number of JET iterations executed. |
| `predictions` | `array` | Per-mutation `evol_combi`, `evol_epi`, and `evol_ind` scores. |
| `conservation` | `array` | Per-position `jet_trace`, `kl_divergence`, `shannon_entropy`, and `gap_fraction`. |
| `score_semantics` | `string` | Interpretation of GEMME mutational effect scores. |

## Limitations & Troubleshooting

- Requires an aligned MSA in FASTA format whose first sequence has no gaps (`-` or `.`).
- Combinatorial multi-site mutations must be comma-separated in strictly ascending residue index order (e.g., `"S45G,I70V"`).
- JET2 evolutionary trace subsampling uses internal stochastic tree sampling across MSA identity bins; increasing `n_iter` reduces trace variance.

## Sources & Citation

**Source**:
- http://www.lcqb.upmc.fr/GEMME/
- https://hub.docker.com/r/elodielaine/gemme

**License**: MIT

**Citation**:
```bibtex
@article{laine2019gemme,
  title = {GEMME: A Simple and Fast Global Epistatic Model Predicting Mutational Effects},
  author = {Laine, Elodie and Karami, Yasaman and Carbone, Alessandra},
  journal = {Molecular Biology and Evolution},
  volume = {36},
  number = {11},
  pages = {2604--2619},
  year = {2019},
  doi = {10.1093/molbev/msz179}
}
```
