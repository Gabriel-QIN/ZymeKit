# CD-HIT

![CD-HIT Banner](assets/banner.jpg)

Cluster supplied rows with CD-HIT. Only equal-length records can share a cluster. Original repository: <https://github.com/weizhongli/cdhit>.

## What It Does

CD-HIT is a fast greedy clustering tool widely used to reduce sequence redundancy and construct non-redundant protein benchmark sets. By replacing redundant all-by-all alignments with a short-word filter before banded global alignment, it clusters large protein collections rapidly at a chosen sequence-identity cutoff.

This toolkit clusters supplied protein records locally with CD-HIT and returns groups of zero-based input indices, ensuring every input sequence appears in exactly one cluster.

**Scientific use cases:**

Deduplicate or group protein sequences by identity threshold before dataset splitting, phylogenetic sampling, or machine-learning benchmarking while keeping exact index traceability even for identical strings.

- **Inputs:** `rows`, `timeout`, `threads`, `identity`.

- **Outputs:** `clusters`.

## How It Works

CD-HIT sorts input records by descending length and greedily assigns each sequence to an existing cluster representative if it passes the short-word filter and meets the global identity threshold. Here the native length-difference ratio is fixed at 1.0, so records of differing lengths cannot merge into the same cluster.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("cdhit", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run cdhit --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/sequence_clustering/cdhit
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/weizhongli/cdhit
publication: https://doi.org/10.1093/bioinformatics/btl158
```

### License

```yaml
software: GPL-2.0-or-later according to the Debian CD-HIT 4.8.1 distribution notice
reference: https://github.com/weizhongli/cdhit
weights: none
data: Synthetic example
redistribution: Preserve the applicable GPL notices and meet the corresponding source obligations.
```

### Citation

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
