# SelenzymeRF

![SelenzymeRF Banner](assets/banner.jpg)

**SelenzymeRF** is a reaction-driven enzyme selection tool that retrieves and ranks candidate enzymes for a target biochemical reaction to support metabolic engineering and synthetic biology pathway design.

Given a query reaction SMILES, SelenzymeRF applies RXNMapper atom-to-atom mapping to identify reacting centers, computes Morgan and reacting-fragment chemical similarity against curated biochemical reactions in MetaNetX, and ranks candidate enzymes using reaction and sequence-derived features.

In enzyme discovery and engineering, SelenzymeRF streamlines retrobiosynthesis and pathway construction by prioritizing known or closely related enzymes capable of catalyzing target or non-natural biochemical transformations.

**In ZymeKit:** This wrapper runs local SelenzymeRF enzyme retrieval on a query `reaction_smiles` (`operation="predict"`, default) using vendored reaction tables and RXNMapper to return top-k ranked enzyme hits, and also supports `operation="lookup_reaction"` for exact MetaNetX reaction cross-reference lookup.

## Installation & Model Weights

Use the `zymeforge-selenzymerf` Conda environment with `LD_LIBRARY_PATH` pointing to `zymeforge/lib` (for RDKit `libstdc++`). Set `SELENZYMERF_DATA` to the directory containing the nine SelenzymeRF data files (`seqs.fasta`, `FP_Morg.npz`, `FP_MorgRF.npz`, `reac_seqs.tsv`, `seq_org.tsv`, `org_lineage.csv`, `reac_smi.csv`, `reac_xref.tsv`, `reac_prop.tsv`).

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

The minimal SelenzymeRF inference runtime is bundled in `selenzy_runtime/`. Requires RDKit, NumPy, SciPy, PyTorch, and `rxnmapper`. All reference tables and fingerprint matrices are loaded from `SELENZYMERF_DATA`.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run selenzymerf --example
python zymekit.py run selenzymerf --file tools/functional_annotation/reaction_informatics/selenzymerf/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/functional_annotation/reaction_informatics/selenzymerf
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `string` | No | `'predict'` | Run SelenzymeRF enzyme retrieval ('predict') or exact MetaNetX table lookup ('lookup_reaction'). |
| `reaction_smiles` | `string | null` | No | `None` | Query reaction SMILES in 'reactants>>products' format for operation='predict'. |
| `top_k` | `integer` | No | `10` | Maximum number of ranked enzyme hits to return. |
| `reaction_id` | `string | null` | No | `None` | MetaNetX reaction identifier for operation='lookup_reaction'. |
| `namespace` | `string | null` | No | `None` | Optional cross-reference source prefix for operation='lookup_reaction'. |

| Output Field | Type | Description |
|---|---|---|
| `result` | `object` | Structured tool output; inspect `schema.json` and `example.ipynb`. |

## Limitations & Troubleshooting

**Hardware:** CPU execution verified. Initial database load takes ~40 seconds (cached in-process via `@lru_cache`); subsequent queries complete in ~4 seconds.

Optional EMBOSS/MSA conservation and host taxonomic distance reranking from the web server are omitted in this standalone API.

**Troubleshooting:**

Ensure `SELENZYMERF_DATA` contains all nine required files and `LD_LIBRARY_PATH` includes the Conda environment's `lib/` directory if RDKit reports a missing `GLIBCXX` symbol.

## Sources & Citation

**Source**:
- https://github.com/RuthStoney/selenzyme2023
- https://doi.org/10.1016/j.csbj.2023.11.039
- https://www.metanetx.org/

**Citation**:
```bibtex
@article{stoney2023selenzymerf,
  author = {Stoney, Ruth A. and Hanko, Erik K. R. and Carbonell, Pablo and Breitling, Rainer},
  title = {{SelenzymeRF}: updated enzyme suggestion software for unbalanced biochemical reactions},
  journal = {Computational and Structural Biotechnology Journal},
  year = {2023},
  volume = {21},
  pages = {5868--5876},
  doi = {10.1016/j.csbj.2023.11.039}
}
```
