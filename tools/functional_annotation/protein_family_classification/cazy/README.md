# CAZy

CAZy family cross-references in the local dbCAN subset. Upstream repository: <https://www.cazy.org/>.

## What It Does

CAZy family cross-references in the local dbCAN subset.

**Scientific use cases:**

Use this operation for protein family classification when you need source, family, records.

- **Inputs:** `family`.

- **Outputs:** `source`, `family`, `records`.

## How It Works

The local snapshot supplies fam-substrate-mapping.tsv. Matches depend on the release and coverage of these files.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-cazy}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `CAZY_DATA` to the directory containing `fam-substrate-mapping.tsv`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("cazy", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run cazy --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/cazy
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `family` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `family` | `string` | Family |
| `records` | `array` | Records |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.cazy.org/
```

### License

```yaml
data: unverified
redistribution: Review upstream terms before distributing.
reference: https://www.cazy.org/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{cazy,
  title = {CAZy},
  howpublished = {\url{https://www.cazy.org/}}
}
```
