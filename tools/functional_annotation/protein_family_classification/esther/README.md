# ESTHER

ESTHER family names by prefix. Original repository: <https://bioweb.supagro.inra.fr/ESTHER/>.

## What It Does

ESTHER is a specialized database of alpha/beta-hydrolase fold proteins, covering esterases, lipases, cholinesterases, and related catalytic families widely used in biocatalysis and plastic or lipid degradation. Prefix-based lookup provides a concise view of related subfamilies within this large enzyme superfamily.

This toolkit searches the local `esther.json` snapshot by family name prefix and returns the matching family records offline.

**Scientific use cases:**

Enumerate ESTHER family names sharing a common prefix when navigating alpha/beta-hydrolase classification hierarchies, checking spelling conventions, or annotating hydrolase screening panels.

- **Inputs:** `prefix`.

- **Outputs:** `source`, `families`.

## How It Works

The adapter scans the local `esther.json` dictionary and collects all family entries whose names match the supplied prefix. Output completeness and naming reflect the exact release of the bundled JSON snapshot.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-esther}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `ESTHER_DATA` to the directory containing `esther.json`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("esther", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run esther --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/esther
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `prefix` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `source` | `string` | Snapshot provenance |
| `families` | `array` | Families |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://bioweb.supagro.inra.fr/ESTHER/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://bioweb.supagro.inra.fr/ESTHER/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{esther,
  title = {ESTHER},
  howpublished = {\url{https://bioweb.supagro.inra.fr/ESTHER/}}
}
```
