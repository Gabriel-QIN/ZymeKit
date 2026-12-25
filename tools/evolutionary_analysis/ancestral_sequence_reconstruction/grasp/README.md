# GRASP

![GRASP Banner](assets/banner.jpg)

**GRASP** (Graphical Representation of Ancestral Sequence Predictions) is a maximum-likelihood ancestral sequence reconstruction framework that models insertion and deletion histories using partial order graphs (POGs).

Given a multiple sequence alignment and a corresponding phylogenetic tree, GRASP performs a two-stage reconstruction: it first infers ancestral indel events across the phylogeny to construct per-node POGs, and then performs joint or marginal empirical Bayes character-state inference under standard amino-acid substitution models (`JTT`, `LG`, `WAG`, `Dayhoff`, `QPFAM`) before extracting the best-supported path for each ancestor.

In enzyme discovery and protein engineering, GRASP enables reconstruction of full-length ancestral proteins across families with frequent insertions and deletions, generating thermostable and soluble scaffolds as well as indel-variant libraries for experimental screening.

**In ZymeKit:** This wrapper executes the local `asr.GRASP` Java engine (`bnkit.jar` / `grasp.jar` located via `GRASP_DATA`) on an inline or file-backed FASTA alignment and Newick tree in either `joint` or `marginal` mode, returning reconstructed ancestral sequences, mean marginal posterior probabilities, POG indel statistics, and labeled Newick and FASTA outputs.

## Installation & Model Weights

GRASP requires Java 11+ (`openjdk`) and the `bnkit.jar` distribution placed in `GRASP_DATA` (or `data/`). Set `GRASP_DATA` and run `./install.sh --check` to verify Java and run `test_api.py`.

```bash
export GRASP_DATA="/path/to/models/active/GRASP"
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-grasp"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

Download the pre-compiled `bnkit.jar` release from the Boden lab `bnkit` repository:

```bash
mkdir -p "$GRASP_DATA"
curl -L "https://github.com/bodenlab/bnkit/releases/download/GRASP_v2.0.0/bnkit.jar" -o "$GRASP_DATA/bnkit.jar"
```

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run grasp --example
python zymekit.py run grasp --file tools/evolutionary_analysis/ancestral_sequence_reconstruction/grasp/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/ancestral_sequence_reconstruction/grasp
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `alignment_fasta` | `string` | yes | `—` | Aligned protein multiple sequence alignment in FASTA format (inline text or readable file path). |
| `tree_newick` | `string` | yes | `—` | Phylogenetic tree in Newick format matching the alignment tip labels. |
| `model` | `string` | no | `'JTT'` | Protein substitution model (`JTT`, `LG`, `WAG`, `Dayhoff`, `QPFAM`). |
| `mode` | `string` | no | `'joint'` | Joint reconstruction (`joint`) or single-node marginal reconstruction (`marginal`). |
| `marginal_node` | `string / null` | no | `None` | Internal node ID (e.g., `'N0'`) when `mode='marginal'`. Defaults to `'N0'`. |
| `indel_method` | `string` | no | `'BEP'` | Indel inference algorithm (`BEP`, `SICP`, `SICML`, `PSP`, `PSML`, `SCIP`, `Gurobi`). |
| `nogap` | `boolean` | no | `True` | Omit gap characters from reconstructed ancestral sequences. |
| `threads` | `integer` | no | `1` | Number of Java worker threads (`1` to `32`). |
| `seed` | `integer` | no | `1` | Random seed passed to GRASP. |
| `timeout` | `integer` | no | `180` | Subprocess timeout in seconds (`1` to `900`). |

| Output Field | Type | Description |
|---|---|---|
| `tool` | `string` | Constant identifier `'GRASP'`. |
| `grasp_version` | `string / null` | GRASP version reported in `ASR.json` (joint mode). |
| `inference_executed` | `boolean` | Always `True` when GRASP completes. |
| `mode` | `string` | Reconstruction mode executed (`joint` or `marginal`). |
| `model` | `string` | Substitution model used. |
| `indel_method` | `string` | Indel inference method used. |
| `extant_count` | `integer` | Number of input extant sequences. |
| `alignment_length` | `integer` | Number of columns in the input alignment. |
| `ancestral_count` | `integer` | Number of reconstructed ancestral records returned. |
| `labeled_tree_newick` | `string` | Newick tree with GRASP depth-first ancestor node labels (`N0`, `N1`, ...). |
| `ancestral_fasta` | `string` | Concatenated FASTA of reconstructed ancestral sequences. |
| `indel_statistics` | `object` | Summary of input gap columns, POG node/edge counts, and indel branching edges. |
| `ancestors` | `array` | Per-node ancestral sequence, lengths, mean marginal posterior (when `mode='marginal'`), and POG metrics. |

## Limitations & Troubleshooting

**Hardware:** CPU only. Large or highly gapped alignments (>1,000 sequences) require substantial JVM heap memory.

Tip labels in `tree_newick` must match the FASTA sequence identifiers in `alignment_fasta`. Joint mode computes the most probable joint sequence without per-site posterior tables (`mean_posterior` is `None`); use `mode='marginal'` to obtain per-site posterior probabilities and `mean_posterior` for a chosen internal node.

**Troubleshooting:**

If `FileNotFoundError` reports missing `bnkit.jar` or `java`, verify `GRASP_DATA` contains `bnkit.jar` and OpenJDK 11+ is on `PATH`.

## Sources & Citation

**Source**:
- https://github.com/bodenlab/bnkit
- https://github.com/bodenlab/GRASP
- https://bodenlab.github.io/GRASP-suite/project/graspcmd/
- https://doi.org/10.1371/journal.pcbi.1010633

**License**: AGPL-3.0

**Citation**:
```bibtex
@article{foley2022grasp,
  author = {Foley, Gabriel and Mora, Ariane and Ross, Connie M. and Bottoms, Scott and S{\"u}tzl, Leander and Lamprecht, Marnie L. and Zaugg, Julian and Essebier, Alexandra and Balderson, Brad and Newell, Rhys and Thomson, Raine E. S. and Kobe, Bostjan and Barnard, Ross T. and Guddat, Luke and Schenk, Gerhard and Carsten, J{\"o}rg and Gumulya, Yosephine and Rost, Burkhard and Haltrich, Dietmar and Sieber, Volker and Gillam, Elizabeth M. J. and Bod{\'e}n, Mikael},
  title = {Engineering indel and substitution variants of diverse and ancient enzymes using Graphical Representation of Ancestral Sequence Predictions ({GRASP})},
  journal = {PLOS Computational Biology},
  year = {2022},
  volume = {18},
  number = {10},
  pages = {e1010633},
  doi = {10.1371/journal.pcbi.1010633}
}
```
