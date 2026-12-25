# HMMER

![HMMER Banner](assets/banner.jpg)

**HMMER** is a probabilistic sequence search suite that builds profile hidden Markov models (profile HMMs) from multiple sequence alignments to detect remote protein homologs with far greater sensitivity than pairwise methods. By modeling position-specific evolutionary conservation across a family alignment, it identifies distant members sharing low overall sequence identity.

From an aligned protein family, `hmmbuild` estimates position-specific match, insertion, and deletion probabilities, and `hmmsearch` scores target protein sequences against the resulting profile using accelerated heuristic filters followed by probabilistic Forward/Viterbi scoring. Reported bit scores and E-values measure how much better the profile explains a target than a random null model, alongside whole-target composition bias and domain counts.

In enzyme discovery and engineering, HMMER is widely used to screen candidate libraries for enzymes carrying conserved catalytic motifs, classify divergent sequences into curated protein families, and mine remote homologs across evolutionary lineages.

**In ZymeKit:** This wrapper runs `hmmbuild --amino` on 2 to 32 inline aligned protein rows (20–1,000 columns) to construct a temporary profile HMM and executes `hmmsearch` against 1 to 32 inline target sequences, returning whole-target `target_index`, `evalue`, `bits`, `bias`, and `reported_domains` from `--tblout`.

## Installation & Model Weights

Run `./install.sh --check` on Linux x86-64 to verify the same HMMER 3.x release for both programs and run the real regression test with no network access. Select a Python 3.10+ interpreter with `PYTHON_BIN` if needed. The default `./install.sh` reuses Python and the binaries on PATH. If they are absent it checks the default prefix and installs `hmmer=3` from Bioconda when needed.

For a dedicated environment, set `TOOL_PREFIX` explicitly. Both commands then require the binaries and Python in that prefix. Configure `HTTPS_PROXY` before a download. An existing complete prefix needs no proxy. To use an offline Conda package cache, set `CONDA_OFFLINE=true`.

```bash
export TOOL_PREFIX="$HOME/.conda/envs/enzyme-hmmsearch"
./install.sh
conda activate "$TOOL_PREFIX"
python test_api.py
```

### Model Weights & Assets

Python 3.10+ and `hmmbuild hmmsearch` on Linux x86-64. Tested with HMMER 3.3.2 and 3.4. No separate model weights are required.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run hmmsearch --example
python zymekit.py run hmmsearch --file tools/sequence_analysis/sequence_search/hmmsearch/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/sequence_analysis/sequence_search/hmmsearch
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rows` | `array` | Yes | `—` | Aligned FASTA for hmmbuild --amino, 2 to 32 equal-length uppercase standard protein rows of 20 to 1000 columns with optional gaps. |
| `targets` | `array` | Yes | `—` | One to 32 uppercase standard protein strings, 20 to 1000 characters each. Written to the target FASTA. |
| `evalue` | `number` | No | `10.0` | Full-sequence reporting threshold via hmmsearch -E. |
| `threads` | `integer` | No | `1` | Workers via --cpu for both commands. |
| `timeout` | `integer` | No | `60` | Maximum seconds per command, passed to subprocess.run. |

| Output Field | Type | Description |
|---|---|---|
| `hits` | `array` | Whole-target hits in report order. Empty if no target was reported. |

## Limitations & Troubleshooting

**Hardware:** CPU only. The temporary directory must allow writing files.

Only inline aligned rows and a temporary profile are supported. Scores depend on target set size.

**Troubleshooting:**

Install both executables from the same HMMER3 release. The reader rejects multiple Stockholm headers, rows with only gaps and inconsistent match widths. An incomplete HMMER table, duplicate target ID or inconsistent domain counts raise an error. The [schema](schema.json) lists the required report fields.

## Sources & Citation

**Source**:
- http://hmmer.org/
- https://github.com/EddyRivasLab/hmmer
- https://doi.org/10.1371/journal.pcbi.1002195

**License**: BSD

**Citation**:
```bibtex
@article{eddy2011accelerated,
  author = {Eddy, Sean R.},
  title = {Accelerated Profile {HMM} Searches},
  journal = {PLOS Computational Biology},
  year = {2011},
  volume = {7},
  number = {10},
  pages = {e1002195},
  doi = {10.1371/journal.pcbi.1002195}
}
```
