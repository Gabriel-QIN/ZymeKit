# MUSCLE

![MUSCLE Banner](assets/banner.jpg)

**MUSCLE** is a widely used multiple sequence alignment program designed for high alignment accuracy and scalability across biological sequence datasets. Version 5 introduces randomized alignment replicates so researchers can evaluate how sensitive downstream evolutionary conclusions are to alignment uncertainty.

MUSCLE 5 provides its standard alignment algorithm (`-align`) alongside the scalable Super5 algorithm (`-super5`) for larger sequence sets. By perturbing hidden Markov model alignment parameters (`-perturb`) and permuting guide-tree branching orders (`-perm`), it generates diverse alternative alignments of comparable accuracy from unaligned amino acid sequences.

In enzyme discovery and engineering, MUSCLE is used to construct multiple sequence alignments for catalytic-residue conservation analysis, phylogenetic tree reconstruction, and testing whether evolutionary inferences across an enzyme family remain robust to alignment variation.

**In ZymeKit:** This wrapper runs a single local MUSCLE 5 replicate (`-align` or `-super5`) on 2 to 32 ungapped standard protein sequences (1–1,000 residues each) with configurable `perm` and `perturb` settings, restoring and returning the aligned `rows` in original input order.

## Installation & Model Weights

Verified with MUSCLE 5.3 and Python 3.13 on Linux x86-64. `./install.sh --check` prints the local executable version and runs both algorithms offline. Set `PYTHON_BIN` to choose a Python interpreter. Running `./install.sh` reuses an existing installation when available.

For a dedicated Conda environment, configure `HTTPS_PROXY` before any downloads and select the prefix explicitly.

Both commands resolve a relative `TOOL_PREFIX` from the calling directory. With an explicit prefix, `--check` requires Python and `muscle` in that environment. Set `CONDA_OFFLINE=true` to install from cached Conda packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-muscle"
./install.sh
conda activate "$TOOL_PREFIX"
python example.py
```

### Model Weights & Assets

The Python adapter uses the standard library. The `muscle` executable must be on `PATH`. No model weights or sequence database are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run muscle --example
python zymekit.py run muscle --file tools/sequence_analysis/sequence_alignment/muscle/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/sequence_alignment/muscle
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | Yes | `—` | Ungapped protein sequences in the desired output order. |
| `timeout` | `integer` | No | `60` | Maximum seconds per native command. |
| `threads` | `integer` | No | `1` | -threads worker count |
| `mode` | `string` | No | `'align'` | Single-alignment algorithm (-align or -super5). |
| `perm` | `string` | No | `'none'` | Guide tree permutation (-perm). |
| `perturb` | `integer` | No | `0` | Perturbation seed (-perturb). Zero disables perturbation. |

| Output Field | Type | Description |
|---|---|---|
| `rows` | `array` | Aligned strings in input order |

## Limitations & Troubleshooting

**Hardware:** CPU only. MUSCLE uses per-call scratch files in a temporary directory. Larger inputs can increase time and memory requirements.

This interface handles one aligned FASTA output. It does not read ensemble FASTA, generate confidence scores or support the MUSCLE 3 command syntax. MUSCLE handles alphabet detection internally, so records that look like nucleotide sequences may be ambiguous.

**Troubleshooting:**

Check the installed release with `muscle -version`. If an option is ignored, the output file is empty, a record is missing or its ungapped sequence changes, the adapter reports an error. See [schema.json](schema.json) and the [direct Super5 comparison](test_api.py).

## Sources & Citation

**Source**:
- https://drive5.com/muscle/
- https://github.com/rcedgar/muscle
- https://doi.org/10.1038/s41467-022-34630-w

**License**: GPL-3.0-only

**Citation**:
```bibtex
@article{edgar2022muscle,
  author = {Edgar, Robert C.},
  title = {{MUSCLE} v5 enables improved estimates of phylogenetic tree confidence by ensemble bootstrapping},
  journal = {Nature Communications},
  volume = {13},
  pages = {6968},
  year = {2022},
  doi = {10.1038/s41467-022-34630-w}
}
```
