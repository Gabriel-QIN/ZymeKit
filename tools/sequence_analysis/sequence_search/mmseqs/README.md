# MMseqs2

Search an inline protein FASTA collection with one supplied protein query. Upstream repository: <https://github.com/soedinglab/MMseqs2>.

## What It Does

Search an inline protein FASTA collection with one supplied protein query.

**Scientific use cases:**

Check a small supplied set for local similarities.

- **Inputs:** `query`, `targets`, `evalue`, `min_identity`, `sensitivity`, `threads`, `timeout`.

- **Outputs:** `hits`.

## How It Works

MMseqs2 easy-search prefilters candidates and reports local alignments. Identity is expressed as a percentage in the result.

MMseqs2 accelerates homology search through three stages: $k$-mer prefiltering, ungapped diagonal scoring, and banded Smith-Waterman alignment. Sequence identity is evaluated alongside the E-value threshold.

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

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("mmseqs", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run mmseqs --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/sequence_search/mmseqs
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
publication: https://doi.org/10.1038/nbt.3988
upstream: https://github.com/soedinglab/MMseqs2
```

### License

```yaml
example: Synthetic example
redistribution: Consult upstream and bundled dependency notices.
software: GPL-3.0 for the tested Debian distribution
source: https://github.com/soedinglab/MMseqs2
weights: none
```

### Citation

```bibtex
@article{mmseqs,
  title={MMseqs2 enables sensitive protein sequence searching for the analysis of massive data sets},
  doi={10.1038/nbt.3988}
}
```
