# reaction2ec

Search EC numbers by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up exact EC cross-references by Rhea identifier. Upstream repository: <https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/EC/reaction2ec>.

## What It Does

Search EC numbers by Rhea reaction SMILES (exact and similarity-ranked against `rhea-reaction-smiles.tsv`) or look up exact EC cross-references by Rhea identifier in `rhea2ec.tsv`.

**Scientific use cases:**

Map candidate biochemical reactions to EC classifications, retrieve exact Rhea-to-EC links, or screen reaction equations locally without network requests.

- **Inputs:** `rhea_id`, `reaction_smiles`, `include_directions`, `direction`, `top_k`, `min_similarity`, `limit`.

## How It Works

Rhea provides balanced directional biochemical reactions paired with EC cross-references. When given a reaction SMILES (`reactants>>products`), this standalone toolkit compares component sets and character trigrams across all directional Rhea reactions (checking forward, reverse, or both directions) and maps matching entries to their EC numbers. Exact `rhea_id` lookup is also preserved.

## Installation & Model Weights

Set `REACTION2EC_DATA` to the directory containing `rhea2ec.tsv` and `rhea-reaction-smiles.tsv`. No external Python packages are required beyond the standard library.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

Standard library Python only. Local Rhea TSV tables (`rhea2ec.tsv`, `rhea-reaction-smiles.tsv`) are resolved via `REACTION2EC_DATA` (fallback `data/`).

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("reaction2ec", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run reaction2ec --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/reaction_informatics/reaction2ec
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.rhea-db.org/
- https://ftp.expasy.org/databases/rhea/tsv/rhea2ec.tsv
```

### License

```yaml
data: unverified
redistribution: Review upstream terms before distributing.
reference: https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/EC/reaction2ec
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{reaction2ec,
  title = {Reaction2EC},
  howpublished = {\url{https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/EC/reaction2ec}}
}
```
