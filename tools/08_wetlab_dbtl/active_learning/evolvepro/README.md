# EVOLVEpro

![EVOLVEpro Banner](assets/banner.jpg)

**EVOLVEpro** is a few-shot directed evolution active learning framework that couples pretrained protein language model (PLM) embeddings with a lightweight top-layer Random Forest regressor to optimize enzyme activity from as few as 10–50 wet-lab assay measurements per round.

For each wild-type and variant sequence, EVOLVEpro computes mean-pooled ESM-2 embeddings from the final transformer layer and fits a top-layer `RandomForestRegressor` (`criterion="friedman_mse"`, `max_features=1.0`) to predict experimental activity and ensemble variance across an untested mutant library. Top-ranked variants are selected for the next DBTL round while protecting locked catalytic positions.

In enzyme engineering campaigns, EVOLVEpro accelerates iterative DBTL rounds for thermostability, catalytic turnover, and soluble expression when experimental screening throughput is limited to 12–96 variants per cycle.

**In ZymeKit:** Executes local ESM-2 embedding extraction and EVOLVEpro Random Forest active learning (`api.py` and `schema.json`) using local HuggingFace ESM-2 checkpoints (`EVOLVEPRO_DATA` / `ESM2_DATA`).

## Installation & Model Weights

Install Python dependencies into a dedicated Conda environment:

```bash
chmod +x install.sh
./install.sh
./install.sh --check
```

Point `EVOLVEPRO_DATA` (or `ESM2_DATA`) to a local HuggingFace ESM-2 checkpoint directory (e.g. `facebook/esm2_t33_650M_UR50D` or `facebook/esm2_t6_8M_UR50D`):

```bash
export EVOLVEPRO_DATA=/path/to/facebook--esm2_t33_650M_UR50D
```

## Quickstart

Run via the unified CLI (`--example` or `--file`):

```bash
python zymekit.py verify evolvepro
python zymekit.py run evolvepro --example
python zymekit.py run evolvepro --file tools/08_wetlab_dbtl/active_learning/evolvepro/examples/request.json
```

Standalone execution from this toolkit directory:

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result["recommendations"][:5])
```

```bash
cd tools/08_wetlab_dbtl/active_learning/evolvepro
EVOLVEPRO_DATA=/path/to/facebook--esm2_t33_650M_UR50D python api.py < examples/request.json
```

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `wt_sequence` | string | Yes | — | Wild-type amino acid sequence. |
| `assay_csv` | string | No | `null` | Path to CSV containing Round-N variants and measured activities. |
| `observed_variants` | array[object] | No | `null` | Inline list of `{"variant": str, "activity": float}` records. |
| `candidate_variants` | array[string] | No | `null` | Explicit untested candidate variant labels (supports multi-mutants like `"S94E:D159H"`). |
| `candidate_positions` | array[integer] | No | `null` | 1-indexed residue positions to expand into single-site saturation candidates. |
| `top_n` | integer | No | `10` | Number of top-ranked next-round mutants to recommend. |
| `regression_type` | string | No | `"randomforest"` | Top-layer regressor (`"randomforest"`, `"ridge"`, or `"gbr"`). |
| `locked_positions` | array[integer] | No | `null` | 1-indexed catalytic positions excluded from candidate recommendations. |
| `device` | string | No | `"auto"` | Compute device (`"auto"`, `"cuda"`, `"cpu"`). |
| `output_dir` | string | No | `null` | Optional directory to write `round_next_recommendations.csv`. |

| Output Field | Type | Description |
|---|---|---|
| `tool` | string | Toolkit identifier (`"evolvepro"`). |
| `plm_model` | string | Resolved local ESM-2 checkpoint name. |
| `embedding_dim` | integer | ESM-2 embedding dimensionality (e.g. `1280` for 650M). |
| `observed_count` | integer | Number of Round-N assay training variants. |
| `candidate_pool_count` | integer | Number of valid untested candidates evaluated. |
| `cv_spearman` | number | Out-of-fold cross-validation Spearman correlation on observed variants. |
| `cv_rmse` | number | Out-of-fold cross-validation RMSE on observed variants. |
| `recommendations` | array[object] | Ranked list of `{rank, variant, predicted_activity, uncertainty_std}`. |

## Limitations & Troubleshooting

- Requires a local ESM-2 checkpoint (`EVOLVEPRO_DATA` or `ESM2_DATA`); missing weights return an error without downloading.
- GPU acceleration (`CUDA_VISIBLE_DEVICES`) is recommended for `esm2_t33_650M_UR50D` when scoring hundreds of variants; CPU is supported for small libraries.
- Sequence lengths above 1,022 residues are truncated to the ESM-2 context window.

## Sources & Citation

**Source**:
- https://github.com/mat10d/EvolvePro
- https://doi.org/10.1126/science.adr6006

**Citation**:
```bibtex
@article{jiang2025evolvepro,
  title = {Rapid in silico directed evolution by a protein language model with EVOLVEpro},
  author = {Jiang, Kaiyi and Yan, Zhaoqing and Di Bernardo, Matteo and Sgrizzi, Samantha R. and Villiger, Lukas and Kayabolen, Alisan and Kim, Byungji and Carscadden, Josephine K. and Hiraizumi, Masahiro and Nishimasu, Hiroshi and Gootenberg, Jonathan S. and Abudayyeh, Omar O.},
  journal = {Science},
  year = {2025},
  volume = {387},
  number = {6732},
  pages = {eadr6006},
  doi = {10.1126/science.adr6006}
}
```
