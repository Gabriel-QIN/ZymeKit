# PANTHER

PAINT annotations for three local PANTHER families only. Original repository: <https://www.pantherdb.org/>.

## What It Does

PANTHER (Protein ANalysis THrough Evolutionary Relationships) classifies proteins into evolutionary families and subfamilies using curated phylogenetic trees and PAINT (Phylogenetic Annotation and INference Tool) ancestral-node annotations. PAINT records capture how molecular functions and biological roles are gained or lost across evolutionary lineages.

This toolkit reads the local PAINT annotation trees for three bundled PANTHER families (`PTHR11589`, `PTHR11707`, and `PTHR23076`) and returns their node structures and root metadata offline.

**Scientific use cases:**

Inspect tree-structured PAINT annotations for one of the three supported reference families when studying phylogenetic function propagation, testing tree parsers, or auditing local annotation snapshots.

- **Inputs:** `family`.

- **Outputs:** `release`, `family`, `nodes`, `root`.

## How It Works

The adapter loads the corresponding local JSON file (`PTHR11589.json`, `PTHR11707.json`, or `PTHR23076.json`) and returns its release tag, root identifier, and node list directly. Families outside this three-file local subset are not included in the snapshot.

## Installation & Model Weights

Supply the local snapshot listed below. On Linux x86-64, run `./install.sh --check` to test the selected Python environment without downloading packages. In both modes, `TOOL_PREFIX` selects `bin/python` ahead of `PYTHON_BIN`. Relative prefixes resolve from the calling directory. Existing environments are checked offline and left unchanged. To create a new dedicated Conda prefix, set `HTTPS_PROXY` for the initial download and run the following commands.

```bash
./install.sh
conda activate "${TOOL_PREFIX:-$HOME/.conda/envs/enzyme-panther}"
python test_api.py
```

### Model Weights & Assets

Python standard library. Set `PANTHER_DATA` to the directory containing `PTHR11589.json`, `PTHR11707.json`, `PTHR23076.json`, or put the files in `data/`. Supply the authorized snapshot before testing.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("panther", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run panther --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/protein_family_classification/panther
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `family` | `string` | Yes | `—` |  |

| Output Field | Type | Description |
|---|---|---|
| `release` | `string` | Database release |
| `family` | `string` | Family |
| `nodes` | `integer` | Nodes |
| `root` | `array` | Root |

## Limitations & Troubleshooting

**Hardware:** The reference example runs on CPU. Larger inputs may require more memory.

Coverage is limited to the selected snapshot.

**Troubleshooting:**

Run `./install.sh --check` from the intended environment. Compare fields to [schema.json](schema.json) and the bundled [request](examples/request.json). Check the executable search path and data permissions before retrying.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.pantherdb.org/
```

### License

```yaml
data: unverified
redistribution: Review original terms before distributing.
reference: https://www.pantherdb.org/
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{panther,
  title = {PANTHER},
  howpublished = {\url{https://www.pantherdb.org/}}
}
```
