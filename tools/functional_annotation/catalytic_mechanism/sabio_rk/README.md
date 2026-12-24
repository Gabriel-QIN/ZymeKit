# SABIO-RK

Read the name and classification metadata for one SABIO-RK EC key, including provisional codes. No kinetic measurements are returned. Original repository: <https://sabiork.h-its.org/>.

## What It Does

SABIO-RK is a curated database of biochemical reaction kinetics that pairs Enzyme Commission (EC) classifications with experimental parameters, reaction equations, and assay conditions. Its hierarchical EC index provides structured naming and level-based classification metadata across enzyme families.

This toolkit queries the local `sabio_rk.json` snapshot by EC number and returns the archived enzyme name and classification metadata only. No kinetic constants or assay measurements are served by this operation.

**Scientific use cases:**

Retrieve standardized EC names and hierarchy levels from the archived SABIO-RK directory when labeling enzyme tables, checking provisional EC keys, or reconciling annotations offline.

- **Inputs:** `ec`.

- **Outputs:** `source`, `ec`, `record`.

## How It Works

The adapter performs an exact lookup against the local `sabio_rk.json` index (5,688 entries, including eight provisional keys, 196 level-zero records, and one record with a null name). Results are returned directly from the pinned file without network access or dynamic querying.

Because outputs depend on the pinned snapshot (SHA-256 `b1f08e1d58f20cfa5e23de1b9a43a8c8b7c46acb1ae3e98b1ef7792bb8a2adda`), kinetic values and newer EC revisions must be obtained from a separate source.

## Installation & Model Weights

Supply the authorized snapshot described below. On Linux x86-64, run `./install.sh --check` with Python 3.10 or later. To create a dedicated Conda environment, set `HTTPS_PROXY` for the initial download and run the commands below.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-sabio_rk}"
python test_api.py
```

`TOOL_PREFIX` selects the interpreter in both modes and takes precedence over `PYTHON_BIN`. With neither variable set, `--check` uses the active Python. Checks and reuse of existing prefixes run offline without installing packages.

### Model Weights & Assets

Python standard library. Set `SABIO_RK_DATA` to the directory containing `sabio_rk.json`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("sabio_rk", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run sabio_rk --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/catalytic_mechanism/sabio_rk
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `ec` | `string` | Yes | `—` | One to four EC levels. A provisional n prefix is accepted at level four. |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `ec` | `string` | EC key after trimming outer whitespace. |
| `record` | `object | null` | Matching metadata or null |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

The provisional prefix `n` belongs only at the fourth level. For example, `1.1.1.n11` is a valid key. Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://sabiork.h-its.org/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://sabiork.h-its.org/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{sabio_rk,
  title = {SABIO-RK},
  howpublished = {\url{https://sabiork.h-its.org/}}
}
```
