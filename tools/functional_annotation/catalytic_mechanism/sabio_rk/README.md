# SABIO-RK

![sabio_rk Banner](assets/banner.jpg)

**SABIO-RK** (System for the Analysis of Biochemical Pathways - Reaction Kinetics) is a curated database focused on biochemical reactions and their quantitative enzyme kinetics. It links reaction equations, kinetic rate laws, and experimentally measured parameters ($K_m$, $V_{max}$, $k_{cat}$, $K_i$) with detailed experimental conditions such as pH, temperature, and buffer composition to support systems biology and kinetic modeling.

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

## Sources & Citation

**Source**:
- https://sabiork.h-its.org/

**Citation**:
```bibtex
@misc{sabio_rk,
  title = {SABIO-RK},
  howpublished = {\url{https://sabiork.h-its.org/}}
}
```
