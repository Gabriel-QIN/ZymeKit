# Rhea

![rhea Banner](assets/banner.jpg)

**Rhea** is an expert-curated knowledgebase of biochemical and transport reactions that uses the ChEBI (Chemical Entities of Biological Interest) ontology to describe reaction participants. Every reaction in Rhea is stoichiometrically and charge-balanced, providing standardized, machine-readable reaction annotations that link directly to UniProtKB enzyme entries and genome-scale metabolic models.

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

## Sources & Citation

**Source**:
- https://www.rhea-db.org/

**Citation**:
```bibtex
@misc{rhea,
  title = {Rhea},
  howpublished = {\url{https://www.rhea-db.org/}}
}
```
