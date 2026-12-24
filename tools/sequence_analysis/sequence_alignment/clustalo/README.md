# Clustal Omega

Compute an ordered protein alignment with Clustal Omega and optional iterative refinement. Upstream repository: <https://www.clustal.org/omega/>.

## What It Does

Align a list of unaligned protein records and return equal-width rows in input order. The adapter runs Clustal Omega locally and streams FASTA through standard input and output.

**Scientific use cases:**

Compare a small set of existing protein records. The optional refinement controls let you reproduce a previous Clustal Omega run and inspect how its gap placements depend on the chosen settings.

- **Inputs:** `rows`, `timeout`, `threads`, `iterations`, `full`, `full_iter`.

- **Outputs:** `rows`.

## How It Works

Clustal Omega builds a guide tree and aligns sequences progressively. It can refine the tree and the profile hidden Markov model over additional iterations. The adapter explicitly selects protein input and FASTA output.

Clustal Omega builds a guide tree using mBed embedding distances and performs progressive profile-profile alignment with HHalign (HMM-HMM alignment).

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

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("clustalo", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run clustalo --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/sequence_alignment/clustalo
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.clustal.org/omega/
- https://doi.org/10.1038/msb.2011.75
```

### License

```yaml
software: GPL-2.0-or-later
reference: https://www.clustal.org/omega/
installed_distributions:
  clustalo:
    version: 1.2.4
    license: GPL-2.0-or-later
redistribution: Review GPL source and notice obligations before redistributing a binary.
data: Synthetic example protein records distributed with this toolkit.
weights: not applicable
```

### Citation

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
