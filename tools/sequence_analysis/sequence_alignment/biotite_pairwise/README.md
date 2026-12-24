# Biotite pairwise alignment

Compute a global pairwise protein alignment and native score using Biotite. Upstream repository: <https://github.com/biotite-dev/biotite>.

## What It Does

Align two complete proteins and return one maximum-scoring global alignment. The native integer score and both gapped strings are available directly in Python.

**Scientific use cases:**

Compare two ungapped protein records and inspect the aligned columns. Choose whether overhanging termini should contribute to the score. Use the same scoring settings for comparisons.

- **Inputs:** `first`, `second`, `gap_open`, `gap_extend`, `matrix`, `terminal_penalty`.

- **Outputs:** `score`, `rows`.

## How It Works

Biotite uses dynamic programming with an affine cost for gaps. Opening a gap costs `gap_open`, then each additional residue in that gap costs `gap_extend`. A substitution matrix supplies the per-residue scores. Several alignments can have the same maximum score.

Global sequence alignment maximizes the affine-gap dynamic programming score over all alignments of sequences $A$ and $B$:

$$S(i,j) = \max\{S(i-1,j-1) + M(A_i, B_j),\; E(i,j),\; F(i,j)\}$$

where opening a gap incurs penalty $g_o$ (`gap_open`) and each extension residue incurs $g_e$ (`gap_extend`).

## Installation & Model Weights

Biotite 2.0.0 requires Python 3.12 or later. On Linux x86-64, `./install.sh --check` prints the package version and tests the current environment offline. Set `PYTHON_BIN` to choose a specific interpreter. Running `./install.sh` reuses a compatible installation when available.

For a dedicated environment, configure `HTTPS_PROXY` before the first download. The script creates the Conda prefix if necessary and installs the exact release from [requirements.txt](requirements.txt).

Both commands resolve a relative `TOOL_PREFIX` from the calling directory. With an explicit prefix, `--check` requires Python and Biotite in that environment. Set `CONDA_OFFLINE=true` to install from cached Conda packages. Offline pip installation also requires a local wheel directory specified by `PIP_FIND_LINKS`.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-biotite_pairwise"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

### Model Weights & Assets

The only direct Python dependency is `biotite==2.0.0`. Its distribution provides the substitution matrices. No pretrained model or external database is used.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("biotite_pairwise", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run biotite_pairwise --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/sequence_alignment/biotite_pairwise
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `first` | `string` | Yes | `—` | Ungapped first protein record. |
| `second` | `string` | Yes | `—` | Ungapped second protein record. |
| `gap_open` | `integer` | No | `-10` | gap_penalty opening score |
| `gap_extend` | `integer` | No | `-1` | gap_penalty extension score |
| `matrix` | `string` | No | `'BLOSUM62'` | Name of the bundled Biotite substitution matrix. |
| `terminal_penalty` | `boolean` | No | `True` | Apply the affine gap cost to leading and trailing gaps. |

| Output Field | Type | Description |
|---|---|---|
| `score` | `integer` | Native alignment score |
| `rows` | `array` | Aligned strings in input order |

## Limitations & Troubleshooting

**Hardware:** CPU only. Time and memory grow with the product of the sequence lengths.

Only global alignment is exposed. Supply raw uppercase protein records without gaps, whitespace or FASTA headers. The score is matrix-dependent and has no probability interpretation.

**Troubleshooting:**

Run `./install.sh --check` to reproduce the [SDK comparison](test_api.py). Verify that Python sees Biotite 2.0.0. Check [schema.json](schema.json) for the accepted matrix names and integer gap bounds.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.biotite-python.org/
- https://www.biotite-python.org/latest/apidoc/biotite.sequence.align.align_optimal.html
- https://github.com/biotite-dev/biotite
- https://doi.org/10.1186/s12859-018-2367-z
```

### License

```yaml
software: BSD-3-Clause
reference: https://github.com/biotite-dev/biotite
installed_distributions:
  biotite:
    license: BSD-3-Clause
    version: 2.0.0
redistribution: Retain copyright, license conditions and disclaimer. Check the terms of bundled matrix data and dependencies separately.
data: Synthetic example FASTA records distributed with this toolkit.
weights: not applicable
```

### Citation

```bibtex
@article{kunzmann2018biotite,
  author = {Kunzmann, Patrick and Hamacher, Kay},
  title = {Biotite: a unifying open source computational biology framework in {Python}},
  journal = {BMC Bioinformatics},
  year = {2018},
  volume = {19},
  pages = {346},
  doi = {10.1186/s12859-018-2367-z}
}
```
