# UniProt

Local Swiss-Prot header by accession only. Upstream repository: <https://www.uniprot.org/>.

## What It Does

Local Swiss-Prot header by accession only.

**Scientific use cases:**

Use this operation for cofactor prediction & annotation when you need source, header.

- **Inputs:** `accession`.

- **Outputs:** `source`, `header`.

## How It Works

The local snapshot supplies swissprot_full_search.fasta. Matches depend on the release and coverage of these files.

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

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("uniprot_function_search", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run uniprot_function_search --input examples/request.json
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
redistribution: Review upstream terms before distributing.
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
