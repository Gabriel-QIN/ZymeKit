# Rhea

![Rhea Banner](assets/banner.jpg)

**Rhea** is an expert-curated knowledgebase of stoichiometrically and charge-balanced biochemical and transport reactions maintained by the Swiss Institute of Bioinformatics.

Rhea describes every reaction participant using the ChEBI (Chemical Entities of Biological Interest) chemical ontology and provides standardized master and directional reaction identifiers linked to UniProtKB enzyme entries and metabolic pathway reconstructions.

In enzyme discovery and engineering, Rhea offers unambiguous, balanced reaction definitions for grounding functional annotation, enzyme–reaction mapping, and genome-scale metabolic modeling.

**In ZymeKit:** This wrapper performs an offline exact-ID lookup of one numeric `rhea_id` (without the `RHEA:` prefix) in a local Rhea TSV export, returning the stored row as text while preserving blank EC fields without inferring or populating missing EC entries.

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

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run rhea --example
python zymekit.py run rhea --file tools/functional_annotation/catalytic_mechanism/rhea/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/catalytic_mechanism/rhea
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://www.rhea-db.org/

**Citation**:
```bibtex
@misc{rhea,
  title = {{Rhea}},
  howpublished = {\url{https://www.rhea-db.org/}}
}
```
