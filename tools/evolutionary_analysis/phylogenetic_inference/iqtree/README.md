# IQ-TREE

![IQ-TREE Banner](assets/banner.jpg)

**IQ-TREE** is a fast, accurate, stochastic maximum-likelihood (ML) software package for inferring phylogenetic trees from multiple sequence alignments. It combines an efficient hill-climbing and stochastic perturbation tree search with **ModelFinder** (automatic substitution model selection) and **UFBoot** (ultrafast bootstrap approximation) to assess branch support.

Widely regarded as a gold standard in phylogenetics, IQ-TREE scales gracefully from small enzyme subfamilies to large phylogenomic supermatrices.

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

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/evolutionary_analysis/phylogenetic_inference/iqtree/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("iqtree", **req)
```

```bash
python zymekit.py run iqtree --input tools/evolutionary_analysis/phylogenetic_inference/iqtree/examples/request.json
```

```bash
cd tools/evolutionary_analysis/phylogenetic_inference/iqtree
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

The default command `python example.py` reads Stockholm input.

[Stockholm](examples/alignment.sto), [A3M](examples/alignment.a3m) and [aligned FASTA](examples/alignment.afa) encode the same four rows and 20 match columns. The [Python example](example.py) maps IDs to labels, discards A3M insertions and dot padding, and converts Stockholm dot gaps to hyphens. Check the resulting [JSON request](examples/request.json).

```bash
python example.py --format stockholm
python example.py --format a3m
python example.py --format fasta
python api.py < examples/request.json
```

```python
from api import run
from example import request

tree = run(**request, empirical_frequencies=True, gamma_categories=4)
assert list(tree["leaf_lengths"]) == request["labels"]
print(tree["newick"])
```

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
