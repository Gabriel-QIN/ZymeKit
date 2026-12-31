# BRENDA

![BRENDA Banner](assets/banner.jpg)

**BRENDA** (BRaunschweig ENzyme DAtabase) is a comprehensive enzyme information system compiling manually extracted and text-mined biochemical, kinetic, and molecular data from primary literature.

Organized by Enzyme Commission (EC) number, BRENDA aggregates substrate specificity, kinetic parameters ($K_m$, $k_{\mathrm{cat}}$), inhibitors, cofactors, optimal pH and temperature profiles, and organismal distributions, and underpins curated atom-mapped reaction datasets such as EnzymeMap.

In enzyme discovery and engineering, BRENDA data anchor reaction-breadth assessment, kinetic benchmarking, and substrate or cofactor profiling across EC families.

**In ZymeKit:** This wrapper queries a local EnzymeMap v2 archive derived from BRENDA 2023 for one four-level numeric `ec` number (such as `1.1.1.1`) and returns the source label and deduplicated `reaction_count` of distinct stored reaction IDs.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run brenda --example
python zymekit.py run brenda --file tools/functional_annotation/catalytic_mechanism/brenda/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/catalytic_mechanism/brenda
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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
- https://www.brenda-enzymes.org/
- https://github.com/hesther/enzymemap

**Citation**:
```bibtex
@misc{brenda,
  title = {{BRENDA} / {EnzymeMap}},
  howpublished = {\url{https://github.com/hesther/enzymemap}}
}
```
