# Clustal Omega

![Clustal Omega Banner](assets/banner.jpg)

**Clustal Omega** is a scalable progressive multiple sequence alignment program built to produce accurate protein alignments across both small homologous families and datasets containing thousands of sequences. It maintains high alignment quality while avoiding quadratic guide-tree bottlenecks on large sequence collections.

Clustal Omega constructs guide trees from pairwise $k$-tuple sequence distances using modified mBed clustering—or an optional full distance matrix (`--full`)—and progressively aligns clusters using hidden Markov model (HMM) profile-profile alignment. Optional combined iterations (`--iterations`) refine both the guide tree and profile HMMs for improved alignment accuracy.

In enzyme discovery and engineering, Clustal Omega is widely used to align homologous enzyme panels for residue conservation analysis, active-site motif comparison, and preparing standardized input alignments for phylogenetic tree inference.

**In ZymeKit:** This wrapper runs local `clustalo` in protein mode (`--seqtype=Protein --output-order=input-order`) on 2 to 32 ungapped standard protein sequences (1–1,000 residues each) with optional distance-matrix (`full`, `full_iter`) and iterative refinement (`iterations`) controls, returning equal-width aligned `rows` in input order.

## Installation & Model Weights

The tested configuration uses Clustal Omega 1.2.4 and Python 3.13 on Linux x86-64. Run `./install.sh --check` for an offline version check and native regression. Set `PYTHON_BIN` to select the active interpreter. Running `./install.sh` reuses a local installation when available.

To create or reuse a specific Conda prefix, set `TOOL_PREFIX`. Configure `HTTPS_PROXY` before a download.

Both commands resolve a relative `TOOL_PREFIX` from the calling directory. With an explicit prefix, `--check` requires Python and `clustalo` in that environment. Set `CONDA_OFFLINE=true` to install from cached Conda packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-clustalo"
./install.sh
conda activate "$TOOL_PREFIX"
python example.py
```

### Model Weights & Assets

The Python adapter uses the standard library and invokes `clustalo` on `PATH`. This operation requires no external model weights, profiles or sequence databases.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run clustalo --example
python zymekit.py run clustalo --file tools/sequence_analysis/sequence_alignment/clustalo/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/sequence_alignment/clustalo
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | Yes | `—` | Complete ungapped protein records in output order. |
| `timeout` | `integer` | No | `60` | Maximum seconds per native command. |
| `threads` | `integer` | No | `1` | --threads worker count |
| `iterations` | `integer` | No | `0` | Combined guide tree and HMM iterations (--iterations). |
| `full` | `boolean` | No | `False` | Use the full initial distance matrix (--full). |
| `full_iter` | `boolean` | No | `False` | Use full distances during iteration (--full-iter). Requires iterations above zero. |

| Output Field | Type | Description |
|---|---|---|
| `rows` | `array` | Aligned strings in input order |

## Limitations & Troubleshooting

**Hardware:** CPU only. A complete distance matrix uses memory proportional to the square of the sequence count. Each call has a private scratch directory.

Only ungapped protein strings are accepted. FASTA identifiers are omitted from the result. Input order is preserved using `--output-order=input-order`. The wrapper restricts the number of refinement rounds to ten.

**Troubleshooting:**

Run `./install.sh --check` and verify the binary version. Check [schema.json](schema.json) for accepted parameters. The [regression test](test_api.py) verifies row integrity, wrapped lines and native output with iterative refinement enabled.

## Sources & Citation

**Source**:
- https://www.clustal.org/omega/
- https://doi.org/10.1038/msb.2011.75

**License**: GPL-2.0-or-later

**Citation**:
```bibtex
@article{sievers2011clustal,
  author = {Sievers, Fabian and Wilm, Andreas and Dineen, David and Gibson, Toby J. and Karplus, Kevin and Li, Weizhong and Lopez, Rodrigo and McWilliam, Hamish and Remmert, Michael and S{\"o}ding, Johannes and Thompson, Julie D. and Higgins, Desmond G.},
  title = {Fast, scalable generation of high-quality protein multiple sequence alignments using {Clustal Omega}},
  journal = {Molecular Systems Biology},
  year = {2011},
  volume = {7},
  pages = {539},
  doi = {10.1038/msb.2011.75}
}
```
