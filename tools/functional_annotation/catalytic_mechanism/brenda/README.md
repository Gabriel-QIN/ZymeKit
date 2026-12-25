# BRENDA

![BRENDA Banner](assets/banner.jpg)

**BRENDA** (BRaunschweig ENzyme DAtabase) is one of the most comprehensive enzyme information systems, compiling manually extracted and text-mined biochemical, kinetic, and molecular data from primary literature. Organized by Enzyme Commission (EC) numbers, it covers substrate specificity, kinetic parameters ($K_m$, $k_{cat}$), inhibitors, cofactors, optimal pH/temperature, and organismal distribution.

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

## Sources & Citation

**Source**:
- https://github.com/hesther/enzymemap

**Citation**:
```bibtex
@misc{brenda,
  title = {BRENDA},
  howpublished = {\url{https://github.com/hesther/enzymemap}}
}
```
