# BLASTp

![BLASTp Banner](assets/banner.jpg)

Pairwise BLASTp on two supplied strings, no external database. Original repository: <https://blast.ncbi.nlm.nih.gov/>.

## What It Does

BLASTp (Basic Local Alignment Search Tool for proteins) is the standard heuristic algorithm for detecting local regions of amino acid sequence similarity between proteins, balancing high sensitivity with rapid execution. By reporting expect values (E-values), bit scores, and percent identity over aligned segments, it underpins homology detection and functional transfer across bioinformatics.

This toolkit compares a single query protein sequence against a single subject protein sequence using BLASTp locally and returns the tabular alignment statistics for each reported high-scoring segment pair (HSP). No external sequence database is queried.

**Scientific use cases:**

Inspect pairwise local similarity between two supplied protein records, check domain-level conservation, or verify parsed fields against a saved BLAST+ tabular report.

- **Inputs:** `first`, `second`, `timeout`, `evalue`.

- **Outputs:** `hits`.

## How It Works

BLASTp seeds local ungapped alignments from high-scoring word hits and extends them into gapped high-scoring segment pairs (HSPs). A single subject may produce zero, one, or multiple HSP rows, and percent identity reflects only the aligned segment rather than the full sequence length.

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to verify BLAST+ 2.x and run the real regression test with no network access. Select a Python 3.10+ interpreter with `PYTHON_BIN` if needed. The default `./install.sh` reuses Python and the binaries on PATH. If they are absent it checks the default prefix and installs `blast=2` from Bioconda when needed.

For a dedicated environment, set `TOOL_PREFIX` explicitly. Both commands then require the binaries and Python in that prefix. Configure `HTTPS_PROXY` before a download. An existing complete prefix needs no proxy. To use an offline Conda package cache, set `CONDA_OFFLINE=true`.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-blastp"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

### Model Weights & Assets

The Python code uses the standard library. It requires the `blastp` executable from BLAST+ on PATH. The local test used BLAST+ 2.16.0. No separate database or model files are needed.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("blastp", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run blastp --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/sequence_search/blastp
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `first` | `string` | Yes | `—` | Query string written to the FASTA record supplied to -query. |
| `second` | `string` | Yes | `—` | Subject string written to the FASTA record supplied to -subject. |
| `timeout` | `integer` | No | `60` | Maximum seconds per native command. |
| `evalue` | `number` | No | `10.0` | -evalue reporting cutoff |

| Output Field | Type | Description |
|---|---|---|
| `hits` | `array` | Local segments in report order. Empty if BLASTp reported no segment. |

## Limitations & Troubleshooting

**Hardware:** The bundled example uses a CPU and a writable temporary directory.

The returned length describes a local segment. The API exposes neither alignment strings nor whole-record coverage. The E-value depends on the search space.

**Troubleshooting:**

A FASTA title, whitespace or a gap in a direct string argument raises `ValueError`. Read FASTA with the [example parser](example.py) first. An incomplete or nonfinite table raises `RuntimeError`. Verify the executable with `./install.sh --check` and check [schema.json](schema.json).

## Sources, License, and Citation

### Sources

```yaml
references:
- https://blast.ncbi.nlm.nih.gov/
publication: https://doi.org/10.1186/1471-2105-10-421
```

### License

```yaml
software: NCBI-PD according to the Bioconda blast 2.16.0 package metadata
reference: https://blast.ncbi.nlm.nih.gov/
weights: none
data: Synthetic example
redistribution: Review the NCBI release and third-party notices before redistribution.
```

### Citation

```bibtex
@article{camacho2009blast,
  author = {Camacho, Christiam and Coulouris, George and Avagyan, Vahram and Ma, Ning and Papadopoulos, Jason and Bealer, Kevin and Madden, Thomas L.},
  title = {{BLAST+}: architecture and applications},
  journal = {BMC Bioinformatics},
  year = {2009},
  volume = {10},
  pages = {421},
  doi = {10.1186/1471-2105-10-421}
}
```
