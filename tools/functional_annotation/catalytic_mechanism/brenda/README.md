# BRENDA

Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023. Original repository: <https://github.com/hesther/enzymemap>.

## What It Does

BRENDA is one of the most comprehensive curated repositories of enzyme functional, biochemical, and kinetic data drawn from the primary literature. The EnzymeMap v2 dataset harmonizes BRENDA reaction records into standardized, atom-mapped chemical transformations annotated with Enzyme Commission (EC) numbers.

This toolkit counts the distinct reaction identifiers (`rxn_idx`) associated with a single EC number in the local `enzymemap-v2-brenda2023.csv.gz` snapshot, providing a fast offline measure of reaction diversity without network requests.

**Scientific use cases:**

Quantify how many distinct archived reactions are cataloged under an EC number when prioritizing enzyme classes for benchmark construction, substrate-scope surveys, or coverage audits. An EC number absent from the snapshot returns a count of zero.

- **Inputs:** `ec`.

- **Outputs:** `source`, `reaction_count`.

## How It Works

The lookup scans the local `enzymemap-v2-brenda2023.csv.gz` table, matches rows by exact EC number, and deduplicates `rxn_idx` values across repeated organism and protein entries. For example, EC `1.1.1.1` appears in 3,552 rows that collapse to 1,800 distinct reactions.

Because reaction counts reflect a pinned local snapshot (SHA-256 `0a70759a7cec5720b6aeb2d63c887a670b9ac2a6ada7c0a1ef3c1740ee3cc2cf`), other EnzymeMap or BRENDA releases may yield different totals.

## Installation & Model Weights

Supply the authorized snapshot described below. On Linux x86-64, run `./install.sh --check` with Python 3.10 or later. To create a dedicated Conda environment, set `HTTPS_PROXY` for the initial download and run the commands below.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-brenda}"
python test_api.py
```

`TOOL_PREFIX` selects the interpreter in both modes and takes precedence over `PYTHON_BIN`. With neither variable set, `--check` uses the active Python. Checks and reuse of existing prefixes run offline without installing packages.

### Model Weights & Assets

Python standard library. Set `BRENDA_DATA` to the directory containing `enzymemap-v2-brenda2023.csv.gz`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("brenda", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run brenda --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/catalytic_mechanism/brenda
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `ec` | `string` | Yes | `—` | Four numeric EC levels, for example 1.1.1.1. |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `reaction_count` | `integer` | Distinct reaction count |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Use four numeric EC levels. For example, `1.1.1` lacks the fourth level. Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/hesther/enzymemap
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://github.com/hesther/enzymemap
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{brenda,
  title = {BRENDA},
  howpublished = {\url{https://github.com/hesther/enzymemap}}
}
```
