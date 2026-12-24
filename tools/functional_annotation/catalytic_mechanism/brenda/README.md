# BRENDA

Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023. Upstream repository: <https://github.com/hesther/enzymemap>.

## What It Does

Count distinct reaction IDs per EC in EnzymeMap v2 derived from BRENDA 2023.

**Scientific use cases:**

Count distinct archived reaction IDs for a single EC number. An absent EC gives a count of zero.

- **Inputs:** `ec`.

- **Outputs:** `source`, `reaction_count`.

## How It Works

The example EC `1.1.1.1` occurs in 3,552 rows. Repeated organism and protein entries share identifiers, leaving 1,800 distinct `rxn_idx` values.

The regression tests use `enzymemap-v2-brenda2023.csv.gz` with SHA-256 `0a70759a7cec5720b6aeb2d63c887a670b9ac2a6ada7c0a1ef3c1740ee3cc2cf`. Other snapshots may yield different results.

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

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("brenda", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run brenda --input examples/request.json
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
redistribution: Review upstream terms before distributing.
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
