# EFI-EST

![EFI-EST Banner](assets/banner.jpg)

**EFI-EST** is the Enzyme Function Initiative Enzyme Similarity Tool, a sequence similarity network (SSN) platform for visualizing and partitioning large protein superfamilies. It enables researchers to map sequence-function relationships across thousands of homologous proteins where phylogenetic trees become difficult to interpret.

In the full EFI-EST workflow, all-by-all BLAST comparisons are performed over Pfam or InterPro families or user-supplied FASTA collections to compute pairwise alignment scores. Edges are filtered across alignment-score thresholds to generate Cytoscape-compatible SSNs whose global connectivity is monitored by convergence ratio (network density) statistics.

In enzyme discovery and engineering, EFI-EST separates broad enzyme superfamilies into putative isofunctional clusters, highlighting uncharacterized subfamilies, guiding target selection for biochemical screening, and revealing sequence-space boundaries between catalytic activities.

**In ZymeKit:** This wrapper is a standalone statistics helper that loads EFI's `pyEFI/statistics.py` module (`compute_conv_ratio`) to compute the dimensionless network density (convergence ratio) from supplied node and edge counts of an existing simple undirected SSN. It does not perform sequence searches or construct similarity networks.

## Installation & Model Weights

Use Linux x86_64 with Conda, Bash, curl, tar and sha256sum. Run from this directory. Set HTTPS_PROXY for downloads.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-efi_est"
./install.sh
export PYTHON_BIN="$TOOL_PREFIX/bin/python"
./install.sh --check
```

For a prepared environment, run only `./install.sh --check`. It uses `$TOOL_PREFIX/bin/python` when the prefix is set, otherwise `PYTHON_BIN` or the active `python`. The check runs the bundled tests offline. Relative paths for `TOOL_PREFIX` and `SOURCE_ARCHIVE` start in the caller's working directory. Installation adds missing source files and leaves existing files in place.

The [Conda package list](requirements.txt) selects Python 3.10. Only the statistics source file is installed under `opt/evolution/EST/lib/pyEFI/pyEFI` in the prefix. There are no weights, reference databases or plotting dependencies.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run efi_est --example
python zymekit.py run efi_est --file tools/evolutionary_analysis/sequence_similarity_networks/efi_est/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/evolutionary_analysis/sequence_similarity_networks/efi_est
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `nodes` | `integer` | yes | `—` | Number of nodes in one undirected simple SSN. |
| `edges` | `integer` | yes | `—` | Unique unordered edges, excluding self loops. |

| Output Field | Type | Description |
|---|---|---|
| `density` | `number` | Dimensionless EFI convergence ratio, edges divided by possible unordered pairs. Higher means denser. |

## Limitations & Troubleshooting

The calculation assumes a simple graph without loops, parallel edges or direction. It cannot verify that these conditions hold given only totals. This package does not construct networks or search sequences.

If a graph has too many edges, check for duplicated pairs and loops. If Python cannot locate statistics.py, check that the interpreter uses the same prefix as the installer.

## Sources & Citation

**Source**:
- https://efi.igb.illinois.edu/efi-est/
- https://github.com/EnzymeFunctionInitiative/EST
- https://doi.org/10.1021/acs.biochem.9b00735

**License**: GPL-3.0-only

**Citation**:
```bibtex
@article{zallot2019efi,
  title = {The {EFI} Web Resource for Genomic Enzymology Tools: Leveraging Protein, Genome, and Metagenome Databases to Discover Novel Enzymes and Metabolic Pathways},
  author = {Zallot, R{\'e}mi and Oberg, Nils and Gerlt, John A.},
  journal = {Biochemistry},
  year = {2019},
  volume = {58},
  number = {41},
  pages = {4169--4182},
  doi = {10.1021/acs.biochem.9b00735}
}
```
