# MAFFT 7

Align short protein sequences with MAFFT 7 and return gapped rows in input order. Original repository: <https://mafft.cbrc.jp/alignment/software/manual/manual.html>.

## What It Does

MAFFT (Multiple Alignment using Fast Fourier Transform) is a fast, high-accuracy multiple sequence alignment tool that excels across both closely related families and divergent multi-domain proteins. By combining FFT-based homologous segment detection with progressive alignment and iterative refinement (`L-INS-i`, `G-INS-i`, `E-INS-i`), it consistently ranks near the top of protein alignment benchmarks.

This toolkit aligns 2–32 short protein sequences on CPU, exposing `run` for ordered row arrays and `align` to preserve identifiers from a FASTA file.

**Scientific use cases:**

Generate a quick automatic alignment for homologous enzyme sequences, or select an explicit pairwise strategy, gap penalty, and iteration count to reproduce an existing alignment protocol.

- **Inputs:** `rows`, `timeout`, `mode`, `threads`, `gap_open`, `maxiterate`, `gap_offset`, `blosum`.

- **Outputs:** `rows`.

## How It Works

MAFFT identifies homologous segments via Fast Fourier Transform of residue physicochemical properties, builds a guide tree, and optionally applies iterative refinement (`maxiterate`) to improve the sum-of-pairs objective. The adapter forces protein scoring (`--amino`) and uses temporary FASTA identifiers so user labels never affect command parsing.

## Installation & Model Weights

Linux x86-64 with Python 3.10+ and MAFFT 7 on `PATH`. The offline check prints the actual version and runs the regression tests. Set `PYTHON_BIN` to select the interpreter.

```bash
./install.sh --check
```

Run `./install.sh` to reuse a local installation. For a dedicated Conda installation, choose a prefix and configure `HTTPS_PROXY` for any downloads. Existing prefixes with both executables are reused.

Both commands resolve a relative `TOOL_PREFIX` from the calling directory. With an explicit prefix, `--check` requires Python and `mafft` in that environment. Set `CONDA_OFFLINE=true` to install from cached Conda packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-mafft"
./install.sh
conda activate "$TOOL_PREFIX"
python example.py
```

### Model Weights & Assets

The Python adapter uses the standard library. The MAFFT distribution provides the executable, helper programs and scoring matrices. No pretrained weights or database download is required.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("mafft", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run mafft --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/sequence_alignment/mafft
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | Yes | `—` | Ordered list of ungapped protein records using the 20 standard residues. |
| `timeout` | `integer` | No | `60` | Maximum seconds per native command. |
| `mode` | `string` | No | `'auto'` | MAFFT strategy flag. Explicit pairwise strategies support maxiterate. |
| `threads` | `integer` | No | `4` | --thread worker count |
| `gap_open` | `number` | No | `1.53` | --op gap opening penalty |
| `maxiterate` | `integer | null` | No | `None` | --maxiterate refinement limit outside auto mode. |
| `gap_offset` | `number | null` | No | `None` | Group alignment offset (--ep). Leave null for MAFFT's native value. |
| `blosum` | `integer` | No | `62` | Protein substitution matrix (--bl). |

| Output Field | Type | Description |
|---|---|---|
| `rows` | `array` | Aligned strings in input order |

## Limitations & Troubleshooting

**Hardware:** CPU only. The example runs with one CPU thread. Scratch files are isolated per call and removed on return.

The wrapper expects complete ungapped protein records. It rejects headers, whitespace, ambiguous residues and already aligned input. Alignment choices can vary by executable version and thread settings.

**Troubleshooting:**

Use `./install.sh --check` to confirm the right executable. The [regression tests](test_api.py) compare a nondefault strategy against direct MAFFT output. Check [schema.json](schema.json) for option bounds and mutual exclusions. An incomplete or altered alignment raises an error.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://mafft.cbrc.jp/alignment/software/
- https://mafft.cbrc.jp/alignment/software/manual/manual.html
- https://doi.org/10.1093/molbev/mst010
```

### License

```yaml
software: MAFFT 7 core uses BSD-style three-clause terms.
reference: https://mafft.cbrc.jp/alignment/software/license.txt
redistribution: Retain the copyright, conditions and disclaimer. Do not imply endorsement. Check each extension separately.
weights: not applicable
data: Synthetic example protein records distributed with this toolkit.
```

### Citation

```bibtex
@article{katoh2013mafft,
  author = {Katoh, Kazutaka and Standley, Daron M.},
  title = {{MAFFT} Multiple Sequence Alignment Software Version 7: Improvements in Performance and Usability},
  journal = {Molecular Biology and Evolution},
  year = {2013},
  volume = {30},
  number = {4},
  pages = {772--780},
  doi = {10.1093/molbev/mst010}
}
```
