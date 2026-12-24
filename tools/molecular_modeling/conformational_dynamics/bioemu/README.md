# BioEmu FASTA reader

Read plain protein FASTA text, report each record's ID and length, and rewrap the sequence lines.

![overview asset](assets/emu.png)

## What It Does

BioEmu is a generative equilibrium ensemble model that samples thousands of statistically independent protein conformations from a single amino-acid sequence, trained on both AlphaFold predictions and large-scale molecular dynamics simulations. In protein engineering, conformational ensembles help capture cryptic pockets, loop flexibility, and alternative catalytic states that static crystal structures miss.

In ZymeKit, this standalone API provides the BioEmu FASTA sequence I/O utility only: it parses plain protein FASTA text, reports each record's identifier and residue length, and rewraps sequence lines to a requested width. It performs no BioEmu inference and produces no 3D structures or ensembles.

**Scientific use cases:**
- Validating that sequence copying or line-width rewrapping preserves record order, unique identifiers, and residue counts before downstream modeling.
- Inspecting rewrapped protein FASTA text in memory without writing intermediate files.

## How It Works

The pinned BioEmu [sequence I/O module](https://github.com/microsoft/bioemu/blob/28d6bac7bb102ee2948a816da2ca280aa2c6ce6b/src/bioemu/seq_io.py) reads and writes FASTA records using Biopython. The local [API](api.py) applies `Bio.SeqIO.parse` and `FastaWriter` directly to in-memory text, enforcing the 20-letter standard protein alphabet and requiring nonempty records with unique IDs.

For context, the full BioEmu model samples equilibrium protein conformations using a score-based denoising diffusion process trained with AlphaFold structures and molecular dynamics ensembles:

$$d\mathbf{x}_t = -\frac{1}{2}\beta(t)\mathbf{x}_t\,dt + \sqrt{\beta(t)}\,d\mathbf{w}_t, \qquad s_\theta(\mathbf{x}_t, t) \approx \nabla_{\mathbf{x}_t} \log p_t(\mathbf{x}_t \mid \text{seq})$$

## Installation & Model Weights

From the copied toolkit directory, use `PYTHON_BIN=python3 ./install.sh --check` to check an existing Python environment with Biopython. With no arguments, `./install.sh` reuses a working interpreter. For a dedicated Conda environment, set `HTTPS_PROXY` before downloads or use `CONDA_OFFLINE=true` with cached packages.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-bioemu-fasta"
./install.sh
conda activate "$TOOL_PREFIX"
./install.sh --check
```

An explicit `TOOL_PREFIX` takes precedence over `PYTHON_BIN`. Relative paths resolve from the caller’s directory. A missing selected interpreter fails the check. An explicit `PYTHON_BIN` never triggers environment creation. The check runs the reader tests without downloading packages. The optional [source verifier](source.py) has a separate purpose. Run `python source.py check` to check a staged copy against the [pinned file hashes](source.lock.json). To stage these files from an existing local checkout, use `BIOEMU_SOURCE_DIR=/path/to/checkout python source.py install`.

The [Conda specification](requirements.txt) selects Python 3.11 and Biopython 1.87. An existing Python 3.13 environment with Biopython 1.88 also passed the reader checks. The FASTA reader requires no model checkpoints, prediction software, external database or staged source directory.

For full BioEmu inference (not automatically downloaded here due to size >5 GB total):
- Python package: `pip install bioemu` (or `pip install bioemu[cuda]`; optional MD/side-chain reconstruction: `pip install bioemu[md]`)
- Checkpoints on Hugging Face: `https://huggingface.co/microsoft/bioemu` (`bioemu-v1.0`, `bioemu-v1.1` default, `bioemu-v1.2`)
- On first use, BioEmu also automatically downloads AlphaFold2 weights (~3.5 GB) to `~/.cache/colabfold/` for MSA/embedding generation.
- Note: Microsoft marks `https://github.com/microsoft/bioemu` as no longer maintained and points to `https://github.com/microsoft/bioemu2`.

## Quickstart

Run via the unified `zymekit` Python API, the `zymekit.py` CLI, the standalone `api.py`, or the interactive `example.ipynb`:

```python
import json
from pathlib import Path
import zymekit

req = json.loads(Path("tools/molecular_modeling/conformational_dynamics/bioemu/examples/request.json").read_text(encoding="utf-8"))
result = zymekit.run("bioemu", **req)
```

```bash
python zymekit.py run bioemu --input tools/molecular_modeling/conformational_dynamics/bioemu/examples/request.json
```

```bash
cd tools/molecular_modeling/conformational_dynamics/bioemu
python api.py < examples/request.json
```

For an interactive walkthrough, open [`example.ipynb`](example.ipynb).

The two short illustrative records in [sequences.fasta](examples/sequences.fasta) come from this project's FASTA summary example. The [Python example](example.py) reads the file into the `fasta` argument and chooses a three-residue width. The matching [JSON request](examples/request.json) can be supplied directly to the CLI.

```bash
python example.py
python api.py < examples/request.json
```

```python
from api import run
from example import request

result = run(**request)
assert result["records"] == [{"id": "one", "length_aa": 4}, {"id": "two", "length_aa": 3}]
assert result["fasta"] == ">one sample\nACD\nE\n>two\nGHT\n"
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `fasta` | `string` | yes | `—` | ASCII FASTA with distinct IDs and uppercase, ungapped standard protein letters. |
| `wrap` | `integer` | no | `60` | Maximum residues per sequence line, passed to Biopython FastaWriter. |

| Output Field | Type | Description |
|---|---|---|
| `record_count` | `integer` |  |
| `records` | `array` |  |
| `fasta` | `string` |  |

## Limitations & Troubleshooting

Only plain, uncompressed FASTA text is accepted. No A3M insertions, alignment gaps or ambiguous residues are supported. Biopython can remove trailing title whitespace. The reader skips blank sequence lines. A valid round trip establishes file compatibility only.

If a record fails validation, check its ID, sequence alphabet and spacing. For example, `call(">empty\n")` returns `ok=False` because the record has no residues. If the optional reference comparison reports missing files, check the pinned snapshot with `python source.py check`.

## Sources, License, and Citation

### Sources

```yaml
references:
  - https://github.com/microsoft/bioemu
  - https://github.com/microsoft/bioemu/blob/28d6bac7bb102ee2948a816da2ca280aa2c6ce6b/src/bioemu/seq_io.py
  - https://biopython.org/docs/latest/api/Bio.SeqIO.FastaIO.html
  - https://doi.org/10.1126/science.adv9817
  - https://doi.org/10.1093/bioinformatics/btp163
```

### License

```yaml
software: MIT
reference: https://github.com/microsoft/bioemu/blob/28d6bac7bb102ee2948a816da2ca280aa2c6ce6b/LICENSE
copyright: Copyright (c) Microsoft Corporation.
redistribution: Retain the copyright and permission notices for the original source.
dependency:
  name: Biopython
  license: Biopython License Agreement or BSD-3-Clause
  reference: https://github.com/biopython/biopython/blob/master/LICENSE.rst
weights: No weights used or redistributed.
data: Two illustrative records from the project's FASTA summary example.
```

### Citation

```bibtex
@article{lewis2025bioemu,
  author = {Lewis, Sarah and Hempel, Tim and Jim{\'e}nez-Luna, Jos{\'e} and others},
  title = {Scalable emulation of protein equilibrium ensembles with generative deep learning},
  journal = {Science},
  year = {2025},
  pages = {eadv9817},
  doi = {10.1126/science.adv9817}
}

@article{cock2009biopython,
  author = {Cock, Peter J. A. and Antao, Tiago and Chang, Jeffrey T. and others},
  title = {{Biopython}: freely available Python tools for computational molecular biology and bioinformatics},
  journal = {Bioinformatics},
  year = {2009},
  volume = {25},
  number = {11},
  pages = {1422--1423},
  doi = {10.1093/bioinformatics/btp163}
}
```
