# MMseqs2

![MMseqs2 Banner](assets/banner.jpg)

**MMseqs2** is an ultra-fast, sensitive sequence search and clustering suite designed to scale protein homology detection to large sequence and metagenomic datasets. It achieves BLAST-like sensitivity at orders-of-magnitude higher speed by prefiltering candidate matches before computing full local alignments.

Its multi-stage search workflow combines spaced $k$-mer matching in an in-memory prefilter, ungapped diagonal scoring, and banded Smith–Waterman local alignment on amino acid sequences. Configurable sensitivity (`-s`), E-value (`-e`), and minimum sequence identity (`--min-seq-id`) thresholds allow callers to trade off recall against runtime.

In enzyme discovery and engineering, MMseqs2 enables rapid screening of candidate enzyme libraries for close or remote homologs, identity-filtered sequence mining, and homology benchmarking across protein variant panels.

**In ZymeKit:** This wrapper runs local `mmseqs easy-search` (`--search-type 1`, with no server index or clustering) for one inline query protein against 1 to 32 inline target sequences (20–1,000 standard residues each) and returns local alignment hits with `target_index`, `identity_percent`, `length`, `evalue`, and `bits`.

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to verify MMseqs2 and run the real regression test with no network access. Select a Python 3.10+ interpreter with `PYTHON_BIN` if needed. The default `./install.sh` reuses Python and the binaries on PATH. If they are absent it checks the default prefix and installs `mmseqs2` from Bioconda when needed.

For a dedicated environment, set `TOOL_PREFIX` explicitly. Both commands then require the binaries and Python in that prefix. Configure `HTTPS_PROXY` before a download. An existing complete prefix needs no proxy. To use an offline Conda package cache, set `CONDA_OFFLINE=true`.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-mmseqs"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

### Model Weights & Assets

Python 3.10+ and `mmseqs` on Linux x86-64. Tested with Debian 13-45111+ds-2 and Bioconda 18.8cc5c. No separate model weights are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run mmseqs --example
python zymekit.py run mmseqs --file tools/sequence_analysis/sequence_search/mmseqs/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/sequence_search/mmseqs
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `query` | `string` | Yes | `—` | Query FASTA record with 20 to 1000 uppercase standard residues. |
| `targets` | `array` | Yes | `—` | One to 32 uppercase standard protein strings, 20 to 1000 characters each. Written to the target FASTA. |
| `evalue` | `number` | No | `0.01` | Maximum expected hits by chance via -e. |
| `min_identity` | `number` | No | `0.0` | Fractional identity threshold via --min-seq-id. |
| `sensitivity` | `number` | No | `5.7` | Prefilter sensitivity via -s. |
| `threads` | `integer` | No | `1` | CPU workers via --threads. |
| `timeout` | `integer` | No | `60` | Maximum seconds per command, passed to subprocess.run. |

| Output Field | Type | Description |
|---|---|---|
| `hits` | `array` | Local alignments in native order. Empty if MMseqs2 reported no alignment. |

## Limitations & Troubleshooting

**Hardware:** CPU only. The temporary directory must allow writing files.

The adapter supports amino-acid easy-search only. It does not perform clustering or access a server index.

**Troubleshooting:**

Use `./install.sh --check` to confirm the executable and allow enough RAM for its in-memory prefilter. A malformed tab-separated record, unknown target ID or nonfinite score raises a report error with the row number. See [schema.json](schema.json) for the input and output contract.

## Sources & Citation

**Source**:
- https://github.com/soedinglab/MMseqs2
- https://doi.org/10.1038/nbt.3988

**License**: GPL-3.0

**Citation**:
```bibtex
@article{steinegger2017mmseqs2,
  author = {Steinegger, Martin and S{\"o}ding, Johannes},
  title = {{MMseqs2} enables sensitive protein sequence searching for the analysis of massive data sets},
  journal = {Nature Biotechnology},
  year = {2017},
  volume = {35},
  number = {11},
  pages = {1026--1028},
  doi = {10.1038/nbt.3988}
}
```
