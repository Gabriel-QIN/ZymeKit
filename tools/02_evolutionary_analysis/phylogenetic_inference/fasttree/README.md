# FastTree

![FastTree Banner](assets/banner.jpg)

**FastTree** is an approximately-maximum-likelihood phylogenetic inference tool built to reconstruct trees from large protein and nucleotide multiple sequence alignments. It overcomes the computational bottleneck of classical maximum-likelihood methods when analyzing thousands to hundreds of thousands of homologous sequences.

FastTree initializes a topology with heuristic neighbor-joining over sequence profiles, refines it via minimum-evolution nearest-neighbor interchanges (NNI) and subtree-prune-regraft (SPR) moves, and optimizes branch lengths and topology under a CAT-like rate heterogeneity approximation with optional gamma rescaling. Internal split reliability is evaluated with Shimodaira-Hasegawa-like (SH-like) local support values, achieving roughly $O(N^{1.5})$ scaling with sequence count.

In enzyme discovery and engineering, FastTree enables rapid phylogenetic organization of massive metagenomic enzyme families, pan-genomic homolog collections, and sequence clusters to resolve subfamilies and select diverse candidates for screening.

**In ZymeKit:** This wrapper executes the local `FastTree` binary on 4 to 40 equal-width aligned protein sequences using `JTT`, `WAG`, or `LG` substitution models, configurable CAT rate categories (or `-nocat`), optional `-gamma` branch-length rescaling, and SH-like local support resampling. It returns the inferred Newick tree, terminal leaf lengths, and internal branches with local support values.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run fasttree --example
python zymekit.py run fasttree --file tools/evolutionary_analysis/phylogenetic_inference/fasttree/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/phylogenetic_inference/fasttree
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://morgannprice.github.io/fasttree/
- https://doi.org/10.1371/journal.pone.0009490

**License**: GPL-2.0-or-later

**Citation**:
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
