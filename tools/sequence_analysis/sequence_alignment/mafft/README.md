# MAFFT

![MAFFT Banner](assets/banner.jpg)

**MAFFT** is a fast, high-accuracy multiple sequence alignment program built to align both closely related protein families and divergent multi-domain sequences. By pairing rapid homologous segment detection with flexible progressive and iterative strategies, it delivers benchmark-leading alignment accuracy across diverse sequence sets.

MAFFT detects homologous segments via the Fast Fourier Transform of amino acid physicochemical properties, constructs a guide tree, and computes a progressive protein alignment. Explicit pairwise strategies (`localpair`, `globalpair`, and `genafpair`) can be combined with iterative refinement (`--maxiterate`), selectable BLOSUM matrices, and gap penalties to optimize alignment quality.

In enzyme discovery and engineering, MAFFT is used to align homologous enzyme families for catalytic-site conservation mapping, prepare clean alignments for profile HMM construction and phylogenetic inference, and inspect mutational patterns across engineered variants.

**In ZymeKit:** This wrapper runs local MAFFT 7 (`--amino --inputorder`) on 2 to 32 ungapped standard protein sequences (1–1,000 residues each) with configurable strategy, BLOSUM matrix, gap penalties, and iterative refinement, returning equal-width aligned `rows` in input order (plus an `align` helper for named sequence dictionaries in Python).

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run mafft --example
python zymekit.py run mafft --file tools/sequence_analysis/sequence_alignment/mafft/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/sequence_alignment/mafft
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://mafft.cbrc.jp/alignment/software/
- https://mafft.cbrc.jp/alignment/software/manual/manual.html
- https://doi.org/10.1093/molbev/mst010

**License**: BSD-3-Clause

**Citation**:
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
