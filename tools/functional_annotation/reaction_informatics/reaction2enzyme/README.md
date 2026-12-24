# reaction2enzyme

Search UniProt enzyme accessions by Rhea reaction SMILES (exact and similarity-ranked against rhea-reaction-smiles.tsv) or look up exact accessions by Rhea identifier. Upstream repository: <https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/function_search/reaction2enzyme>.

## What It Does

Search UniProt enzyme accessions by Rhea reaction SMILES (exact and similarity-ranked against `rhea-reaction-smiles.tsv`) or look up exact UniProt cross-references by Rhea identifier in `rhea2uniprot.tsv`.

**Scientific use cases:**

Retrieve candidate enzyme UniProt accessions for a target biochemical reaction, or resolve exact Rhea-to-UniProt links locally without network requests.

- **Inputs:** `rhea_id`, `reaction_smiles`, `include_directions`, `direction`, `top_k`, `min_similarity`, `limit`.

## How It Works

Rhea links balanced directional biochemical reactions to curated UniProt enzyme entries. When given a reaction SMILES (`reactants>>products`), this standalone toolkit compares component sets and character trigrams across all directional Rhea reactions and aggregates UniProt accessions from top-ranked matches. Exact `rhea_id` lookup is also preserved.

## Installation & Model Weights

Set `REACTION2ENZYME_DATA` to the directory containing `rhea2uniprot.tsv` and `rhea-reaction-smiles.tsv`. No external Python packages are required beyond the standard library.

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

Standard library Python only. Local Rhea TSV tables (`rhea2uniprot.tsv`, `rhea-reaction-smiles.tsv`) are resolved via `REACTION2ENZYME_DATA` (fallback `data/`).

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("reaction2enzyme", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run reaction2enzyme --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/reaction_informatics/reaction2enzyme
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
| `limit` | `integer` | No | `100` | Maximum number of unique UniProt accessions returned. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** CPU only, standard library Python. Low memory footprint.

Similarity matching operates on normalized SMILES component sets and character trigrams rather than RDKit reaction fingerprints.

**Troubleshooting:**

Ensure `REACTION2ENZYME_DATA` points to a readable directory containing both `rhea2uniprot.tsv` and `rhea-reaction-smiles.tsv`. Provide exactly one of `rhea_id` or `reaction_smiles`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://www.rhea-db.org/
- https://ftp.expasy.org/databases/rhea/tsv/rhea2uniprot.tsv
```

### License

```yaml
data: unverified
redistribution: Review upstream terms before distributing.
reference: https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/function_search/reaction2enzyme
software: unverified
weights: unverified
```

### Citation

```bibtex
@misc{reaction2enzyme,
  title = {Reaction2Enzyme},
  howpublished = {\url{https://github.com/Gabriel-QIN/ZymeForge/tree/dev/src/zymeforge/tools/function_search/reaction2enzyme}}
}
```
