# KEGG Reaction

Read a KEGG reaction title and optionally preserve the complete description from a local list. Upstream repository: <https://www.genome.jp/kegg/reaction/>.

## What It Does

Read reaction titles from the local KEGG list.

**Scientific use cases:**

Read the first name from a list entry. For records without a name, the title can be an equation.

- **Inputs:** `accession`, `include_description`.

- **Outputs:** `record`.

## How It Works

The tested list has 12,490 distinct identifiers. Each row contains a bare or `rn:`-prefixed identifier and a tab-separated description.

The regression tests use `kegg-reaction-list.tsv` with SHA-256 `502685f60b877a6cca6bdbba0c5fd51f14795f60d9ad2eae4114e72a77c12113`. Other snapshots may yield different results.

## Installation & Model Weights

Supply the authorized snapshot described below. On Linux x86-64, run `./install.sh --check` with Python 3.10 or later. To create a dedicated Conda environment, set `HTTPS_PROXY` for the initial download and run the commands below.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-kegg_reaction}"
python test_api.py
```

`TOOL_PREFIX` selects the interpreter in both modes and takes precedence over `PYTHON_BIN`. With neither variable set, `--check` uses the active Python. Checks and reuse of existing prefixes run offline without installing packages.

### Model Weights & Assets

Python standard library. Set `KEGG_REACTION_DATA` to the directory containing `kegg-reaction-list.tsv`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("kegg_reaction", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run kegg_reaction --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/catalytic_mechanism/kegg_reaction
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `accession` | `string` | Yes | `—` | Uppercase R and five digits. |
| `include_description` | `boolean` | No | `False` | Preserve the complete text field including synonyms and equation. |

| Output Field | Type | Description |
|---|---|---|
| `record` | `object | null` | Matching metadata or null |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Use the bare uppercase ID in requests. Supply `R00001` for a stored `rn:R00001`. Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.genome.jp/kegg/reaction/
```

### License

```yaml
data: unverified
redistribution: Review upstream terms before distributing.
reference: https://www.genome.jp/kegg/reaction/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{kegg_reaction,
  title = {KEGG Reaction},
  howpublished = {\url{https://www.genome.jp/kegg/reaction/}}
}
```
