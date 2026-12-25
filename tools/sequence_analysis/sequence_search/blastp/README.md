# BLASTp

![BLASTp Banner](assets/banner.jpg)

**BLASTp** is the standard heuristic sequence search algorithm for detecting local regions of amino acid similarity between protein sequences, balancing search sensitivity with rapid execution. By scoring aligned segments with expect values (E-values), bit scores, and percent identity, it provides a statistical foundation for homology detection and functional annotation across bioinformatics.

BLASTp seeds local ungapped alignments from short high-scoring word hits and extends them using a substitution matrix and affine gap penalties into gapped high-scoring segment pairs (HSPs). Because alignments are strictly local, a single query–subject comparison can yield zero, one, or multiple HSPs, and reported percent identity reflects only each aligned segment rather than whole-sequence coverage.

In enzyme discovery and engineering, BLASTp is routinely used to identify putative homologs, verify conserved catalytic domains across divergent sequences, and quantify local sequence identity when curating enzyme families or benchmarking designed variants.

**In ZymeKit:** This wrapper executes local pairwise `blastp` (`-query` against `-subject`, with no external database) on two supplied standard amino acid sequences (1–1,000 residues each) and returns tabular HSP statistics (`identity_percent`, `length`, `evalue`, and `bit_score`) filtered by `-evalue`.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run blastp --example
python zymekit.py run blastp --file tools/sequence_analysis/sequence_search/blastp/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/sequence_search/blastp
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://blast.ncbi.nlm.nih.gov/
- https://doi.org/10.1186/1471-2105-10-421

**License**: NCBI-PD

**Citation**:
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
