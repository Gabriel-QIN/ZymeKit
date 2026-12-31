# UniKP

![UniKP Banner](assets/banner.jpg)

**UniKP** is a unified machine-learning framework for predicting three core enzyme kinetic constants—turnover number (`kcat`, s⁻¹), Michaelis constant (`Km`, mM), and catalytic efficiency (`kcat_Km`, s⁻¹ mM⁻¹)—from enzyme amino-acid sequences and substrate SMILES strings. By pairing pretrained protein and chemical language models with tree-based regression, it enables rapid, structure-free kinetic screening across diverse enzyme–substrate pairs.

UniKP encodes each enzyme sequence into a 1,024-dimensional mean-pooled ProtT5-XL-UniRef50 representation $\mathbf{e}_{\text{ProtT5}}$ and each substrate into a 1,024-dimensional SMILES Transformer representation $\mathbf{s}_{\text{SMILES}}$, avoiding manual descriptor engineering or 3D docking. The concatenated vector $\mathbf{x} = [\mathbf{e}_{\text{ProtT5}};\, \mathbf{s}_{\text{SMILES}}] \in \mathbb{R}^{2048}$ is scored by pretrained `ExtraTreesRegressor` ensembles of $T$ randomized decision trees in $\log_{10}$ space before back-transforming to linear kinetic units:

$$
\hat{y} = \frac{1}{T} \sum_{t=1}^{T} f_t(\mathbf{x}), \qquad \hat{k} = 10^{\hat{y}}
$$

In enzyme discovery and engineering, UniKP supports high-throughput screening of enzyme–substrate pairs prior to wet-lab kinetics assays, ranking candidate variants by predicted catalytic efficiency, and parameterizing genome-scale metabolic models.

**In ZymeKit:** This wrapper runs pretrained UniKP inference (`operation="predict"`) combining ProtT5-XL-UniRef50 protein embeddings, SMILES Transformer substrate embeddings, and `ExtraTreesRegressor` checkpoints for `kcat`, `Km`, or `kcat_Km`. It also supports zero-dependency auditing of archived UniKP JSON exports for unit and $\log_{10}$/linear consistency (`operation="inspect_report"`).

## Installation & Model Weights

Set `PYTHON_BIN` to an environment containing PyTorch, NumPy, Transformers, and scikit-learn (e.g., `prediction-restored/bin/python3.11`) and `UNIKP_DATA` to the local UniKP model directory:

```bash
export PYTHON_BIN=/path/to/conda/envs/tool/bin/python3.11
export UNIKP_DATA=/path/to/model_weights
bash install.sh --check
```

Point `UNIKP_DATA` to a directory containing:

- `unikp_predict.py`
- `plm/prot_t5_xl_uniref50/`
- `pretrained/trfm_12_23000.pkl` and `pretrained/vocab.pkl`
- `model/official/UniKP for {kcat,Km,kcat_Km}.pkl`

No weights are stored inside this toolkit directory, and `schema.json` keeps `"assets": []` so `UNIKP_DATA` can reference the full multi-directory bundle directly.

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run unikp --example
python zymekit.py run unikp --file tools/enzyme_properties/enzyme_kinetics/unikp/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/enzyme_kinetics/unikp
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained UniKP inference ('predict') or audit an exported JSON report ('inspect_report'). |
| `sequence` | `string` | No | — | Enzyme amino-acid sequence (whitespace and trailing '*' are removed; sequences >1,000 residues use first 500 + last 500). |
| `substrate_smiles` | `string` | No | — | Substrate SMILES string. |
| `task` | `kcat` \| `Km` \| `kcat_Km` | No | `"kcat"` | Kinetic parameter to predict: 'kcat' (s^-1), 'Km' (mM), or 'kcat_Km' (s^-1 mM^-1). |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for ProtT5-XL embedding. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': JSON predictions mapping with task, unit, prediction, and prediction_log10. |
| `tolerance` | `number` | No | `1e-06` | For operation='inspect_report': absolute tolerance in [0, 1] in log10 units. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

- CPU: ~16 GB RAM recommended for ProtT5-XL-UniRef50 (FP32) and the `ExtraTreesRegressor` pickles.
- GPU: optional NVIDIA GPU (~12 GB VRAM recommended for ProtT5-XL-UniRef50 in FP32).

- Sequences longer than 1,000 residues are truncated to the first 500 + last 500 residues.
- SMILES tokenized lengths above 218 tokens are truncated to the first 109 + last 109 tokens.
- Predictions are statistical estimates and should be verified experimentally.

- `Set UNIKP_DATA ...`: export `UNIKP_DATA` pointing to the local UniKP model directory.
- `Requested CUDA device is unavailable`: pass `device="cpu"` or `device="auto"`, or verify `CUDA_VISIBLE_DEVICES`.

## Sources & Citation

**Source**:
- https://github.com/Luo-SynBioLab/UniKP
- https://doi.org/10.1038/s41467-023-44113-1

**Citation**:
```bibtex
@article{yu2023unikp,
  author = {Yu, Han and Deng, Huaxiang and He, Jiahui and others},
  title = {{UniKP}: a unified framework for the prediction of enzyme kinetic parameters},
  journal = {Nature Communications},
  year = {2023},
  doi = {10.1038/s41467-023-44113-1},
  url = {https://doi.org/10.1038/s41467-023-44113-1}
}
```
