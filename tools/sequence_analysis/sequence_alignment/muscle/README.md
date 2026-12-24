# MUSCLE 5

![MUSCLE Banner](assets/banner.jpg)

Muscle is widely-used software for making multiple alignments of biological sequences.

Muscle achieves highest scores on Balibase, Bralibase and Balifam benchmark tests and scales to thousands of sequences or structures on a commodity desktop computer.

Muscle supports generating an ensemble of alternative alignments with the same high accuracy obtained with default parameters. By comparing downstream predictions from different alignments, such as trees, a biologist can evaluate the robustness of conclusions against alignment variation caused by ambiguities and errors.

Align short protein records with MUSCLE 5 and restore input order after a single replicate. Original repository: <https://github.com/rcedgar/muscle>.

## What It Does

Align short protein records with MUSCLE 5. Choose the standard algorithm or Super5 and obtain a single alignment with the original input order restored.

**Scientific use cases:**

Use the default alignment for a small set of protein records. Supply a specific algorithm, guide tree permutation and perturbation seed to reproduce one previously configured replicate.

- **Inputs:** `rows`, `timeout`, `threads`, `mode`, `perm`, `perturb`.

- **Outputs:** `rows`.

## How It Works

MUSCLE can perturb its alignment parameters and permute its guide tree to produce different replicates. Super5 groups records before alignment. Its output order may differ from the input order, so the adapter tracks each sequence with a generated FASTA ID.

MUSCLE 5 constructs an ensemble of diverse multiple sequence alignments by perturbing HMM parameters and guide-tree permutation orders (`perm`, `perturb`).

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("muscle", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run muscle --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/sequence_alignment/muscle
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://drive5.com/muscle/
- https://github.com/rcedgar/muscle
- https://doi.org/10.1038/s41467-022-34630-w
```

### License

```yaml
software: GPL-3.0-only
reference: https://github.com/rcedgar/muscle
installed_distributions:
  muscle:
    version: "5.3"
    license: GPL-3.0-only
redistribution: Check the terms of the selected distribution, including GPL source and notice obligations.
data: Synthetic example protein records distributed with this toolkit.
weights: not applicable
```

### Citation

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
