# CD-HIT

![CD-HIT Banner](assets/banner.jpg)

**CD-HIT** is a fast greedy sequence clustering program widely used to reduce sequence redundancy and construct non-redundant protein datasets. It partitions large protein collections at a specified sequence-identity threshold without computing exhaustive all-against-all alignments.

CD-HIT sorts input protein sequences by descending length and greedily assigns each sequence to the first existing cluster representative that passes a short-word ($k$-mer) filter and meets the banded global sequence-identity cutoff (`-c`). Sequences that do not match an existing representative seed new clusters.

In enzyme discovery and engineering, CD-HIT is routinely used to deduplicate homologous enzyme hits, create homology-reduced train/test splits for machine learning benchmarks, and select non-redundant representatives for phylogenetic sampling or experimental characterization.

**In ZymeKit:** This wrapper executes local `cd-hit` on 2 to 32 standard protein sequences (11–1,000 residues each) at an `identity` threshold between 0.7 and 1.0 with the length-difference cutoff fixed at `-s 1.0` (so only equal-length records share a cluster), returning `clusters` as groups of zero-based input indices.

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to verify CD-HIT 4.x and run the real regression test with no network access. Select a Python 3.10+ interpreter with `PYTHON_BIN` if needed. The default `./install.sh` reuses Python and the binaries on PATH. If they are absent it checks the default prefix and installs `cd-hit=4` from Bioconda when needed.

For a dedicated environment, set `TOOL_PREFIX` explicitly. Both commands then require the binaries and Python in that prefix. Configure `HTTPS_PROXY` before a download. An existing complete prefix needs no proxy. To use an offline Conda package cache, set `CONDA_OFFLINE=true`.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-cdhit"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

### Model Weights & Assets

The code uses the Python standard library and `cd-hit` on PATH. The local test used CD-HIT 4.8.1 with OpenMP support. No database or model weights are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run cdhit --example
python zymekit.py run cdhit --file tools/sequence_analysis/sequence_clustering/cdhit/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/sequence_clustering/cdhit
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | Yes | `—` | Input records in original order, with one row per FASTA record. |
| `timeout` | `integer` | No | `60` | Maximum seconds per native command. |
| `threads` | `integer` | No | `1` | -T worker count |
| `identity` | `number` | No | `1.0` | -c identity threshold with word size 5 |

| Output Field | Type | Description |
|---|---|---|
| `clusters` | `array` | Groups of zero-based input indices |

## Limitations & Troubleshooting

**Hardware:** CPU only. The native command receives a 128 MB memory setting. A writable temporary directory is required.

Group order comes from CD-HIT. The first array position in a group need not identify its representative. No representative sequence is returned.

**Troubleshooting:**

If a record contains fewer than 11 residues, the API raises `ValueError` before invoking CD-HIT. For a malformed membership report, check the installed CD-HIT version and rerun `./install.sh --check`. See [schema.json](schema.json) for the complete input and output contract.

## Sources & Citation

**Source**:
- https://github.com/weizhongli/cdhit
- https://doi.org/10.1093/bioinformatics/btl158

**License**: GPL-2.0-or-later

**Citation**:
```bibtex
@article{li2006cdhit,
  author = {Li, Weizhong and Godzik, Adam},
  title = {{Cd-hit}: a fast program for clustering and comparing large sets of protein or nucleotide sequences},
  journal = {Bioinformatics},
  year = {2006},
  volume = {22},
  number = {13},
  pages = {1658--1659},
  doi = {10.1093/bioinformatics/btl158}
}
```
