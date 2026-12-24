# SABIO-RK

Read the name and classification metadata for one SABIO-RK EC key, including provisional codes. No kinetic measurements are returned. Upstream repository: <https://sabiork.h-its.org/>.

## What It Does

SABIO-RK EC names and classification only.

**Scientific use cases:**

Read the archived name and classification. No kinetic measurements are available here.

- **Inputs:** `ec`.

- **Outputs:** `source`, `ec`, `record`.

## How It Works

The tested directory has 5,688 entries including eight provisional keys, 196 records at level zero and one record with a null name.

The regression tests use `sabio_rk.json` with SHA-256 `b1f08e1d58f20cfa5e23de1b9a43a8c8b7c46acb1ae3e98b1ef7792bb8a2adda`. Other snapshots may yield different results.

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

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("sabio_rk", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run sabio_rk --input examples/request.json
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
redistribution: Review upstream terms before distributing.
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
