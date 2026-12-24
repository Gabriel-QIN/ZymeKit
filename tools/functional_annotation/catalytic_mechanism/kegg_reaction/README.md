# KEGG Reaction

Read a KEGG reaction title and optionally preserve the complete description from a local list. Original repository: <https://www.genome.jp/kegg/reaction/>.

## What It Does

KEGG REACTION is a curated reference database of biochemical transformations used across metabolic pathway reconstruction, enzyme annotation, and reaction-informatics workflows. Each entry assigns a stable `R` identifier linked to chemical equations, substrates, products, and associated enzymatic classes.

This toolkit looks up a reaction identifier in the local `kegg-reaction-list.tsv` snapshot and returns its primary title and optional full description without making network requests.

**Scientific use cases:**

Resolve bare or `rn:`-prefixed KEGG reaction IDs into human-readable names during pathway auditing, reaction table normalization, or cross-database mapping. When a record lacks a trivial name, the entry's chemical equation is returned as its title.

- **Inputs:** `accession`, `include_description`.

- **Outputs:** `record`.

## How It Works

The adapter indexes the tab-separated `kegg-reaction-list.tsv` snapshot (12,490 distinct identifiers), stripping any optional `rn:` prefix to match bare accessions deterministically. Each entry yields the primary reaction name and, when requested, the full description field containing alternative names and the reaction equation.

Results depend on the pinned local snapshot (SHA-256 `502685f60b877a6cca6bdbba0c5fd51f14795f60d9ad2eae4114e72a77c12113`); newer KEGG releases may contain additional or revised reaction definitions.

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

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("kegg_reaction", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run kegg_reaction --input examples/request.json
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
redistribution: Review original terms before distributing.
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
