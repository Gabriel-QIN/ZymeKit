# Rhea

Look up one exact ID in a local Rhea TSV. A blank EC column is preserved. The reviewed snapshot has no populated EC entries. Original repository: <https://www.rhea-db.org/>.

## What It Does

Rhea is an expert-curated, ChEBI-based knowledgebase of balanced biochemical reactions that underpins enzyme annotation across UniProtKB/Swiss-Prot and major metabolic resources. It assigns unique numeric identifiers to master reactions and their directional variants to support unambiguous cross-referencing.

This toolkit looks up a Rhea identifier in the local `rhea.tsv` snapshot and returns the matching entry along with its verbatim EC cross-reference field, operating fully offline.

**Scientific use cases:**

Confirm whether a specific Rhea ID is present in the bundled local export and inspect the exact EC text stored alongside it during database reconciliation or benchmark provenance checks.

- **Inputs:** `rhea_id`.

- **Outputs:** `record`.

## How It Works

The adapter searches the local `rhea.tsv` export (36,552 unique IDs) by exact Rhea identifier and preserves the `ec_numbers` column verbatim without inferring or fetching missing links. In the tested snapshot (SHA-256 `376391539e13b49f4090df25ce56dc8d122e24b55b317c2087df30c44568e7cb`), every `ec_numbers` field is blank.

A blank field reflects only the contents of this local export and does not indicate whether another Rhea release or external resource maps the reaction to an EC number.

## Installation & Model Weights

Supply the authorized snapshot described below. On Linux x86-64, run `./install.sh --check` with Python 3.10 or later. To create a dedicated Conda environment, set `HTTPS_PROXY` for the initial download and run the commands below.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-rhea}"
python test_api.py
```

`TOOL_PREFIX` selects the interpreter in both modes and takes precedence over `PYTHON_BIN`. With neither variable set, `--check` uses the active Python. Checks and reuse of existing prefixes run offline without installing packages.

### Model Weights & Assets

Python standard library. Set `RHEA_DATA` to the directory containing `rhea.tsv`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("rhea", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run rhea --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/catalytic_mechanism/rhea
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rhea_id` | `string` | Yes | `—` | Numeric part of a Rhea identifier. |

| Output Field | Type | Description |
|---|---|---|
| `record` | `object | null` | Matching metadata or null |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Use `10001` as a string. Remove the `RHEA:` prefix before calling. Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.rhea-db.org/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://www.rhea-db.org/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{rhea,
  title = {Rhea},
  howpublished = {\url{https://www.rhea-db.org/}}
}
```
