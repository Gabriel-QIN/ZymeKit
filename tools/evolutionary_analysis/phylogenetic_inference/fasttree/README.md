# FastTree

Build an approximate maximum-likelihood tree from one protein alignment.

## What It Does

FastTree infers approximately maximum-likelihood phylogenetic trees from large protein or nucleotide alignments orders of magnitude faster than classical likelihood methods, scaling smoothly to thousands of sequences. It combines an initial neighbor-joining topology with iterative NNI/SPR refinement and Shimodaira-Hasegawa-like local support values.

This toolkit builds an approximate maximum-likelihood tree from a single protein alignment and returns the Newick string together with parsed terminal branch lengths, internal edges, and any local support values.

Rapidly reconstruct a phylogeny from a protein alignment, compare topologies across file formats, or inspect how substitution rate models affect branch lengths while addressing each tip directly by its label.

## How It Works

FastTree builds an approximate neighbor-joining starting tree, refines its topology with heuristic nearest-neighbor interchanges and subtree moves, and optimizes branch lengths. The default protein likelihood model is JTT with 20 CAT rate categories, and local support values reflect comparisons against neighboring topologies.

### Approximate maximum-likelihood tree inference

FastTree builds an initial neighbor-joining topology using the criterion:

$$Q(i,j) = (n-2)\,d(i,j) - \sum_{k=1}^{n} d(i,k) - \sum_{k=1}^{n} d(j,k)$$

and then refines topology and branch lengths with nearest-neighbor interchanges (NNI) and subtree-prune-regraft (SPR) moves to maximize the approximate log-likelihood:

$$\ell(T, \mathbf{b} \mid D) = \sum_{j=1}^{L} \log \sum_{r} \pi_r P(D_j \mid T, \mathbf{b}, r)$$

## Installation & Model Weights

Use Python 3.10+ with the `FastTree` executable on PATH. Running `./install.sh --check` checks the version and compares the adapter with a native calculation. A plain `./install.sh` reuses an existing installation. For a new Linux x86-64 Conda environment, set `HTTPS_PROXY` and choose an unused prefix.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-fasttree"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

An explicit prefix supplies both executables. The installer leaves existing incomplete prefixes unchanged.

The Python adapter uses only the standard library. The installer requests FastTree 2.2.0, the version used for the local CPU comparison. The executable supplies the model matrices.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/evolutionary_analysis/phylogenetic_inference/fasttree/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("fasttree", **req)
```

```bash
python zymekit.py run fasttree --input tools/evolutionary_analysis/phylogenetic_inference/fasttree/examples/request.json
```

```bash
cd tools/evolutionary_analysis/phylogenetic_inference/fasttree
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

The default command `python example.py` reads Stockholm input.

[Stockholm](examples/alignment.sto), [A3M](examples/alignment.a3m) and [aligned FASTA](examples/alignment.afa) encode four rows and 20 match columns. The [Python example](example.py) maps the IDs to labels, removes lowercase A3M insertions and dot padding, and translates Stockholm dot gaps to hyphens. The [JSON request](examples/request.json) contains normalized rows.

```bash
python example.py --format stockholm
python example.py --format a3m
python example.py --format fasta
python api.py < examples/request.json
```

```python
from api import run
from example import request

tree = run(**request, model="LG", resamples=0)
assert len(tree["leaf_lengths"]) == 4
assert all(edge["support"] is None for edge in tree["internal_branches"])
print(tree["newick"])
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | yes | `—` | Equal-width aligned proteins in FASTA order. Every row must contain at least one residue. |
| `labels` | `array / null` | no | `None` | One unique FASTA label per input row. Defaults to Row_1, Row_2 and so on. |
| `timeout` | `integer` | no | `60` | Maximum seconds per native command. |
| `wag` | `boolean` | no | `False` | Use -wag instead of the default JTT model. |
| `model` | `string / null` | no | `None` | Use the default JTT model, -wag or -lg. Leave null when wag is true. |
| `categories` | `integer` | no | `20` | CAT rate categories (-cat). One selects -nocat. |
| `gamma` | `boolean` | no | `False` | Use -gamma to rescale branch lengths after CAT optimization. |
| `resamples` | `integer` | no | `1000` | Local support replicates (-boot). Zero disables support (-nosupport). |
| `seed` | `integer / null` | no | `None` | Pass -seed for local support resampling. Requires resamples above zero. |

| Output Field | Type | Description |
|---|---|---|
| `newick` | `string` | Tree with branch lengths |
| `leaf_lengths` | `object` | Terminal branch lengths keyed by input label, in input order. |
| `internal_branches` | `array` | Internal edges and the tip labels on their descendant side in this Newick representation. |

## Limitations & Troubleshooting

The root position follows the serialized unrooted tree. A support value is local to an internal split. It does not represent a whole-tree bootstrap frequency. Short teaching alignments have few informative columns.

If the executable is missing, check its case with `command -v FastTree`. If a model combination is rejected, supply `model="WAG"` alone or use the original `wag=True` argument alone. See the [schema](schema.json).

## Sources, License, and Citation

### Sources

```yaml
references:
- https://morgannprice.github.io/fasttree/
- https://doi.org/10.1371/journal.pone.0009490
```

### License

```yaml
data: Illustrative alignment, no external data package.
redistribution: Review original terms before distributing.
reference: https://morgannprice.github.io/fasttree/
software: GPL-2.0-or-later
source: Bioconda package metadata
version: 2.2.0
weights: No separate checkpoint.
```

### Citation

```bibtex
@article{price2010fasttree,
  title = {{FastTree} 2 -- Approximately Maximum-Likelihood Trees for Large Alignments},
  author = {Price, Morgan N. and Dehal, Paramvir S. and Arkin, Adam P.},
  journal = {PLoS ONE},
  year = {2010},
  volume = {5},
  number = {3},
  pages = {e9490},
  doi = {10.1371/journal.pone.0009490}
}
```
