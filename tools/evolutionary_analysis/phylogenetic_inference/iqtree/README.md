# IQ-TREE

![IQ-TREE Banner](assets/banner.jpg)

**IQ-TREE** is a stochastic maximum-likelihood (ML) software package for inferring phylogenetic trees from multiple sequence alignments of proteins or nucleotides. It addresses the combinatorial challenge of exploring tree space accurately and efficiently across both small gene families and large phylogenomic datasets.

The algorithm maintains a pool of candidate trees and alternates nearest-neighbor interchange (NNI) hill-climbing with stochastic perturbations to escape local optima. In full workflows, IQ-TREE pairs tree search with empirical and parametric substitution models, discrete gamma rate heterogeneity, automatic model selection via ModelFinder, and ultrafast bootstrap (UFBoot) branch support.

In enzyme discovery and protein engineering, IQ-TREE reconstructs family phylogenies to trace functional divergence, define subfamily clades, guide ancestral sequence reconstruction, and prioritize distant homologs for experimental characterization.

**In ZymeKit:** This wrapper runs the local `iqtree` binary on 4 to 40 equal-width aligned protein sequences using fixed `LG`, `JTT`, or `WAG` substitution models with optional `+F` empirical frequencies and `+G` discrete gamma rate categories. It returns the inferred unrooted Newick tree, terminal leaf lengths, and internal branch lengths without running ModelFinder or bootstrap support.

## Installation & Model Weights

With Python 3.10+ and IQ-TREE 3.x already on PATH, run `./install.sh --check` for a version check, real calculation and CLI comparison. The script reuses an existing installation without downloading data. For a separate Conda installation on Linux x86-64, set `HTTPS_PROXY` and use an unused prefix.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-iqtree"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

An explicit prefix determines both executables. The installer leaves existing incomplete prefixes unchanged.

Python standard library and the `iqtree` executable. The installer requests IQ-TREE 3.1.4, the version used for the local CPU comparison. Substitution matrices are built in. No downloaded weight or database is needed.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run iqtree --example
python zymekit.py run iqtree --file tools/evolutionary_analysis/phylogenetic_inference/iqtree/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/phylogenetic_inference/iqtree
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | yes | `—` | Equal-width aligned proteins in FASTA order. Every row must contain at least one residue. |
| `labels` | `array / null` | no | `None` | One unique FASTA label per input row. Defaults to Row_1, Row_2 and so on. |
| `timeout` | `integer` | no | `60` | Maximum seconds per native command. |
| `threads` | `integer` | no | `1` | -nt worker count |
| `model` | `string` | no | `'LG'` | -m protein substitution model |
| `seed` | `integer` | no | `1` | -seed random seed |
| `empirical_frequencies` | `boolean` | no | `False` | Append +F to the -m model to use observed frequencies. |
| `gamma_categories` | `integer / null` | no | `None` | Append +G followed by this number of rate categories to -m. Omit for constant rates. |

| Output Field | Type | Description |
|---|---|---|
| `newick` | `string` | Tree with branch lengths |
| `leaf_lengths` | `object` | Terminal branch lengths keyed by input label, in input order. |
| `internal_branches` | `array` | Internal edges and the tip labels on their descendant side in this Newick representation. |

## Limitations & Troubleshooting

The Newick representation places an arbitrary root on the unrooted tree. The serialized descendant tip groups provide no evidence for the direction of evolution. No bootstrap or branch support calculation is included.

If a label check fails, ensure that every FASTA ID is unique after splitting on whitespace. If the limit expires, increase `timeout` within its documented range. The [schema](schema.json) lists the supported fields.

## Sources & Citation

**Source**:
- https://www.iqtree.org/
- https://doi.org/10.1093/molbev/msu300
- https://www.iqtree.org/doc/Command-Reference

**License**: GPL-2.0-or-later

**Citation**:
```bibtex
@article{nguyen2015iqtree,
  title = {{IQ-TREE}: A Fast and Effective Stochastic Algorithm for Estimating Maximum-Likelihood Phylogenies},
  author = {Nguyen, Lam-Tung and Schmidt, Heiko A. and von Haeseler, Arndt and Minh, Bui Quang},
  journal = {Molecular Biology and Evolution},
  year = {2015},
  volume = {32},
  number = {1},
  pages = {268--274},
  doi = {10.1093/molbev/msu300}
}
```
