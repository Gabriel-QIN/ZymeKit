# HMMER profile search

Score supplied targets against a temporary profile built from an existing alignment. Original repository: <https://github.com/EddyRivasLab/hmmer>.

## What It Does

HMMER (`hmmsearch`) builds probabilistic profile hidden Markov models (profile HMMs) from multiple sequence alignments and searches protein target sequences for remote homologs with far greater sensitivity than pairwise methods. Position-specific match, insertion, and deletion probabilities allow profile HMMs to capture conserved catalytic motifs and family signatures across divergent lineages.

This toolkit constructs a temporary profile HMM from a supplied protein alignment and scores a list of inline target sequences against it, returning whole-sequence scores and domain counts offline.

**Scientific use cases:**

Screen a small collection of candidate enzyme sequences against a curated family alignment, detect remote homologs with conserved motifs, or compare bit scores across related target sets.

- **Inputs:** `rows`, `targets`, `evalue`, `threads`, `timeout`.

- **Outputs:** `hits`.

## How It Works

The adapter runs `hmmbuild` to convert the input alignment into a temporary profile HMM and then executes `hmmsearch` against the supplied targets, parsing whole-sequence scores and domain counts from `--tblout`. Statistical significance reflects how much better the profile model explains a target than a random null sequence model.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("hmmsearch", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run hmmsearch --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/sequence_analysis/sequence_search/hmmsearch
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
publication: https://doi.org/10.1371/journal.pcbi.1002195
```

### License

```yaml
example: Synthetic example
redistribution: Consult original and bundled dependency notices.
software: BSD for HMMER 3.3.2
source: https://github.com/EddyRivasLab/hmmer
weights: none
```

### Citation

```bibtex
@article{hmmsearch,
  title={Accelerated Profile HMM Searches},
  doi={10.1371/journal.pcbi.1002195}
}
```
