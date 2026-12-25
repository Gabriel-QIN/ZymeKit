# Reaction2EC

![Reaction2EC Banner](assets/banner.jpg)

**Reaction2EC** is an offline reaction-to-EC mapping utility that links biochemical reaction equations and Rhea reaction identifiers to Enzyme Commission (EC) classifications.

Using directional reaction SMILES tables and EC cross-references from the Rhea knowledgebase, Reaction2EC matches query reactions (`reactants>>products`) in forward, reverse, or both directions by combining exact matching with component-set and character-trigram similarity, and also supports direct lookup by numeric Rhea identifier.

In enzyme discovery and engineering, Reaction2EC translates target metabolic reactions into candidate EC classes, bridging retrobiosynthetic route planning with sequence- and structure-based enzyme mining.

**In ZymeKit:** This wrapper queries local Rhea TSV snapshots (`rhea-reaction-smiles.tsv` and `rhea2ec.tsv`) offline by either `reaction_smiles` (with configurable `direction`, `top_k`, `min_similarity`, and `limit`) or exact numeric `rhea_id` without network requests or model inference.

## Installation & Model Weights

Set `REACTION2EC_DATA` to the directory containing `rhea2ec.tsv` and `rhea-reaction-smiles.tsv`. No external Python packages are required beyond the standard library.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

Standard library Python only. Local Rhea TSV tables (`rhea2ec.tsv`, `rhea-reaction-smiles.tsv`) are resolved via `REACTION2EC_DATA` (fallback `data/`).

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run reaction2ec --example
python zymekit.py run reaction2ec --file tools/functional_annotation/reaction_informatics/reaction2ec/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/reaction_informatics/reaction2ec
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `rhea_id` | `string | null` | No | `None` | Numeric Rhea identifier for exact table lookup (mutually exclusive with reaction_smiles). |
| `reaction_smiles` | `string | null` | No | `None` | Reaction SMILES in 'reactants>>products' format for exact and component/trigram similarity search (mutually exclusive with rhea_id). |
| `include_directions` | `boolean` | No | `False` | For rhea_id lookup, match MASTER_ID instead of RHEA_ID. |
| `direction` | `string` | No | `'both'` | Reaction direction(s) to compare when searching by reaction_smiles. |
| `top_k` | `integer` | No | `10` | Maximum number of ranked Rhea reaction matches to return for reaction_smiles search. |
| `min_similarity` | `number` | No | `0.3` | Minimum similarity threshold in [0, 1] for reaction_smiles search. |
| `limit` | `integer` | No | `100` | Maximum number of unique EC references returned. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** CPU only, standard library Python. Minimal memory footprint.

Similarity matching operates on normalized SMILES component sets and character trigrams rather than RDKit reaction fingerprints.

**Troubleshooting:**

Ensure `REACTION2EC_DATA` points to a readable directory containing both `rhea2ec.tsv` and `rhea-reaction-smiles.tsv`. Provide exactly one of `rhea_id` or `reaction_smiles`.

## Sources & Citation

**Source**:
- https://www.rhea-db.org/
- https://ftp.expasy.org/databases/rhea/tsv/rhea2ec.tsv
