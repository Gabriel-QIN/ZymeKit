# UniProt

Local Swiss-Prot header by accession only. Original repository: <https://www.uniprot.org/>.

## What It Does

UniProtKB/Swiss-Prot provides manually reviewed protein sequences paired with concise descriptive headers containing protein names, source organisms, and gene symbols. Fast offline lookup of Swiss-Prot accessions is useful for validating enzyme identifiers and enriching annotation tables in reproducible local pipelines.

This toolkit retrieves the raw FASTA header for a supplied Swiss-Prot accession from the local `swissprot_full_search.fasta` snapshot without performing sequence alignment or network queries.

**Scientific use cases:**

Verify whether an accession exists in the bundled Swiss-Prot reference file and pull its reviewed description line when labeling cofactor annotations, enzyme candidate lists, or archived hits.

- **Inputs:** `accession`.

- **Outputs:** `source`, `header`.

## How It Works

The adapter scans or indexes the local `swissprot_full_search.fasta` snapshot by accession identifier and returns the matching FASTA header string verbatim. Because no external API is queried, match availability and description wording depend strictly on the release and coverage of the local snapshot.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-uniprot_function_search}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `UNIPROT_FUNCTION_SEARCH_DATA` to the directory containing `swissprot_full_search.fasta`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("uniprot_function_search", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run uniprot_function_search --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/cofactor_prediction_and_annotation/uniprot_function_search
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `accession` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `header` | `string | null` | Matching FASTA header or null |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.uniprot.org/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://www.uniprot.org/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{uniprot_function_search,
  title = {UniProt},
  howpublished = {\url{https://www.uniprot.org/}}
}
```
