# SelenzymeRF

Retrieve and rank candidate enzymes for a query reaction SMILES using SelenzymeRF (RXNMapper atom mapping plus Morgan and reacting-fragment similarity), or look up one MetaNetX reaction with operation='lookup_reaction'. Upstream repository: <https://github.com/RuthStoney/selenzyme2023>.

## What It Does

Retrieve and rank candidate enzyme sequences for a query reaction SMILES using SelenzymeRF (RXNMapper atom mapping combined with Morgan and reacting-fragment fingerprint similarity), or perform exact MetaNetX reaction lookup with `operation="lookup_reaction"`.

**Scientific use cases:**

Identify candidate enzymes catalyzing a target or orphan biochemical reaction, prioritize enzyme sequences by reacting-fragment conservation, or inspect MetaNetX reaction cross-references locally.

- **Inputs:** `operation`, `reaction_smiles`, `top_k`, `reaction_id`, `namespace`.

## How It Works

SelenzymeRF combines overall reaction similarity with reacting-fragment (RF) similarity centered on atoms undergoing bond changes identified by RXNMapper. For binary Morgan/RF fingerprints $\mathbf{a}$ and $\mathbf{b}$, pairwise similarity is measured with the Tanimoto coefficient:

$$T(\mathbf{a}, \mathbf{b}) = \frac{\mathbf{a} \cdot \mathbf{b}}{\lVert \mathbf{a} \rVert_1 + \lVert \mathbf{b} \rVert_1 - \mathbf{a} \cdot \mathbf{b}}$$

Candidate enzymes linked to top-ranked MetaNetX reactions are returned with their UniProt accession, EC number, similarity scores, and amino-acid sequence.

Official repository: https://github.com/RuthStoney/selenzyme2023

SelenzymeRF ranks candidate enzymes for a target metabolic reaction using a Random Forest combining reaction similarity, sequence similarity, and taxonomic distance.

## Installation & Model Weights

Use the `zymeforge-selenzymerf` Conda environment with `LD_LIBRARY_PATH` pointing to `zymeforge/lib` (for RDKit `libstdc++`). Set `SELENZYMERF_DATA` to the directory containing the nine SelenzymeRF data files (`seqs.fasta`, `FP_Morg.npz`, `FP_MorgRF.npz`, `reac_seqs.tsv`, `seq_org.tsv`, `org_lineage.csv`, `reac_smi.csv`, `reac_xref.tsv`, `reac_prop.tsv`).

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

The minimal SelenzymeRF inference runtime is bundled in `selenzy_runtime/`. Requires RDKit, NumPy, SciPy, PyTorch, and `rxnmapper`. All reference tables and fingerprint matrices are loaded from `SELENZYMERF_DATA`.

## Quickstart

### Python (`zyme_tools`)

```python
import zyme_tools

result = zyme_tools.run("selenzymerf", **request)
```

### CLI (`zyme_tools.py`)

```bash
python zyme_tools.py run selenzymerf --input examples/request.json
```

### Standalone `api.py`

```bash
cd tools/functional_annotation/reaction_informatics/selenzymerf
python api.py < examples/request.json
```

### Interactive Notebook

Open [`example.ipynb`](example.ipynb) for an executable walkthrough with single and batch examples.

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/RuthStoney/selenzyme2023
- https://doi.org/10.1016/j.csbj.2023.11.039
- https://www.metanetx.org/
```

### License

```yaml
data: MetaNetX 4.4, CC BY 4.0 with upstream exceptions as recorded in reac_xref.tsv
redistribution: Review upstream terms before distributing.
reference: https://github.com/RuthStoney/selenzyme2023
software: unverified
weights: Not used
```

### Citation

```bibtex
@misc{selenzymerf,
  title = {Selenzyme},
  howpublished = {\url{https://github.com/RuthStoney/selenzyme2023}}
}
```
