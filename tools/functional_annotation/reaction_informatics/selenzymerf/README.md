# SelenzymeRF

![selenzymerf Banner](assets/banner.jpg)

**SelenzymeRF** is a machine learning–based enzyme selection tool tailored for metabolic engineering and synthetic biology pathway design. Utilizing Random Forest models trained on reaction similarity, sequence features, and phylogenetic distance to the target host organism, it ranks candidate enzymes for a given biochemical reaction to streamline pathway construction.

## Installation & Model Weights

Use the `zymeforge-selenzymerf` Conda environment with `LD_LIBRARY_PATH` pointing to `zymeforge/lib` (for RDKit `libstdc++`). Set `SELENZYMERF_DATA` to the directory containing the nine SelenzymeRF data files (`seqs.fasta`, `FP_Morg.npz`, `FP_MorgRF.npz`, `reac_seqs.tsv`, `seq_org.tsv`, `org_lineage.csv`, `reac_smi.csv`, `reac_xref.tsv`, `reac_prop.tsv`).

```bash
PYTHON_BIN=python bash install.sh --check
python example.py
```

### Model Weights & Assets

The minimal SelenzymeRF inference runtime is bundled in `selenzy_runtime/`. Requires RDKit, NumPy, SciPy, PyTorch, and `rxnmapper`. All reference tables and fingerprint matrices are loaded from `SELENZYMERF_DATA`.

## Quickstart

### Python (`zymekit`)

```python
import zymekit

result = zymekit.run("selenzymerf", **request)
```

### CLI (`zymekit.py`)

```bash
python zymekit.py run selenzymerf --input examples/request.json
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

## Sources & Citation

**Source**:
- https://github.com/RuthStoney/selenzyme2023
- https://doi.org/10.1016/j.csbj.2023.11.039
- https://www.metanetx.org/

**Citation**:
```bibtex
@misc{selenzymerf,
  title = {Selenzyme},
  howpublished = {\url{https://github.com/RuthStoney/selenzyme2023}}
}
```
