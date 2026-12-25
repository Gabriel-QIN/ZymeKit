# SABIO-RK

![SABIO-RK Banner](assets/banner.jpg)

**SABIO-RK** (System for the Analysis of Biochemical Pathways—Reaction Kinetics) is a curated database focused on biochemical reactions and quantitative enzyme kinetics.

SABIO-RK links standardized reaction equations and Enzyme Commission (EC) classifications—including provisional EC codes—with kinetic rate laws, measured parameters ($K_m$, $V_{\max}$, $k_{\mathrm{cat}}$, $K_i$), and experimental assay conditions such as pH, temperature, and buffer composition.

In enzyme discovery and engineering, SABIO-RK supports standardized EC nomenclature checks and provides structured biochemical context for kinetic modeling and pathway analysis.

**In ZymeKit:** This wrapper performs an offline lookup of one EC key (`ec`, one to four levels, accepting a provisional `n` prefix at level four) in a local SABIO-RK JSON directory snapshot and returns only the EC name and classification metadata; no kinetic measurements are returned.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run sabio_rk --example
python zymekit.py run sabio_rk --file tools/functional_annotation/catalytic_mechanism/sabio_rk/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/catalytic_mechanism/sabio_rk
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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
  title = {{SABIO-RK}},
  howpublished = {\url{https://sabiork.h-its.org/}}
}
```
