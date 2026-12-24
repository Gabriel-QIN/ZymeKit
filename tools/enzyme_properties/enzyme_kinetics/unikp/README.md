# UniKP

Standalone pretrained inference wrapper and JSON report auditor for **UniKP** (unified enzyme kinetic parameter prediction: `kcat`, `Km`, and `kcat_Km`).

## What It Does

**UniKP** is a unified machine-learning framework for predicting all three core enzyme kinetic constants—turnover number (`kcat`, s⁻¹), Michaelis constant (`Km`, mM), and catalytic efficiency (`kcat_Km`, s⁻¹ mM⁻¹)—from enzyme sequences and substrate SMILES strings. By pairing pretrained protein and chemical language models with tree-based regression, it offers fast, structure-free kinetic screening across diverse enzyme–substrate pairs to guide rational engineering and metabolic modeling.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): runs pretrained inference concatenating ProtT5-XL-UniRef50 protein embeddings and SMILES Transformer embeddings into the `ExtraTreesRegressor` checkpoints.
- `operation="inspect_report"`: performs a zero-dependency check of archived UniKP JSON exports for unit and log10/linear consistency.

**Scientific use cases:**
- Predicting turnover number (`kcat`, s⁻¹), Michaelis constant (`Km`, mM), and catalytic efficiency (`kcat_Km`, s⁻¹ mM⁻¹).
- Screening enzyme–substrate pairs prior to wet-lab kinetics assays.
- Auditing exported UniKP JSON reports for unit and scale mismatches.

## How It Works

UniKP encodes each enzyme sequence into a 1,024-dimensional mean-pooled ProtT5-XL-UniRef50 representation and each substrate into a 1,024-dimensional SMILES Transformer representation, avoiding manual descriptor engineering or 3D docking. The concatenated 2,048-dimensional vector is passed to pretrained `ExtraTreesRegressor` ensembles that average predictions across randomized decision trees in $\log_{10}$ space before back-transforming to linear kinetic units. Legacy scikit-learn 0.24.2 tree pickles are reconstructed safely in memory by the deployment wrapper.

The concatenated enzyme-substrate vector is $\mathbf{x} = [\mathbf{e}_{\text{ProtT5}};\, \mathbf{s}_{\text{SMILES}}] \in \mathbb{R}^{2048}$. An `ExtraTreesRegressor` ensemble of $T$ randomized trees predicts the $\log_{10}$ kinetic constant and maps it back to linear units:

$$
\hat{y} = \frac{1}{T} \sum_{t=1}^{T} f_t(\mathbf{x}), \qquad \hat{k} = 10^{\hat{y}}
$$

**Original repository:** [https://github.com/Luo-SynBioLab/UniKP](https://github.com/Luo-SynBioLab/UniKP)

![UniKP architecture overview](https://github.com/Luo-SynBioLab/UniKP/blob/3ad5576aaa2c8c0dd0e0b6c283c1d365ab23c6ea/Figures/UniKP.png?raw=true)

## Installation & Model Weights

Set `PYTHON_BIN` to an environment containing PyTorch, NumPy, Transformers, and scikit-learn (e.g., `prediction-restored/bin/python3.11`) and `UNIKP_DATA` to the local UniKP model directory:

```bash
export PYTHON_BIN=/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11
export UNIKP_DATA=/data2026/public/ZymeScientist/models/active/UniKP
bash install.sh --check
```

Point `UNIKP_DATA` to a directory containing:

- `unikp_predict.py`
- `plm/prot_t5_xl_uniref50/`
- `pretrained/trfm_12_23000.pkl` and `pretrained/vocab.pkl`
- `model/official/UniKP for {kcat,Km,kcat_Km}.pkl`

No weights are stored inside this toolkit directory, and `schema.json` keeps `"assets": []` so `UNIKP_DATA` can reference the full multi-directory bundle directly.

**Local environment (this machine):**
- Python interpreter: `/data2026/public/ZymeScientist/environments/prediction-restored/bin/python3.11`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/UniKP`

## Quickstart

Run `unikp` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/enzyme_kinetics/unikp/examples/request.json").read_text()) if Path("tools/enzyme_properties/enzyme_kinetics/unikp/examples/request.json").exists() else {}
result = zymekit.run("unikp", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run unikp --input tools/enzyme_properties/enzyme_kinetics/unikp/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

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

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/Luo-SynBioLab/UniKP
- https://github.com/Luo-SynBioLab/UniKP/tree/3ad5576aaa2c8c0dd0e0b6c283c1d365ab23c6ea
- https://github.com/Luo-SynBioLab/UniKP/blob/3ad5576aaa2c8c0dd0e0b6c283c1d365ab23c6ea/README.md#license
- https://doi.org/10.1038/s41467-023-44113-1
upstream_images:
  overview: https://github.com/Luo-SynBioLab/UniKP/blob/3ad5576aaa2c8c0dd0e0b6c283c1d365ab23c6ea/Figures/UniKP.png
```

### License

```yaml
software: GPL version 3 is stated in the README. A standalone license file and the scope of individual grants remain unverified.
reference: https://github.com/Luo-SynBioLab/UniKP/blob/3ad5576aaa2c8c0dd0e0b6c283c1d365ab23c6ea/README.md#license
weights: No independent terms were verified for bundled serialized files or externally sourced weights.
data: Third-party datasets, vocabularies and components require separate review.
redistribution: Verify the applicable grant before distributing any component. Only local inspection of an authorized copy is documented.
artwork: Verify the rights for the linked figure before republishing it.
```

### Citation

```bibtex
@misc{unikp,
  title = {{UniKP}},
  author = {Yu, Han and Deng, Huaxiang and He, Jiahui and others},
  howpublished = {\url{https://github.com/Luo-SynBioLab/UniKP/tree/3ad5576aaa2c8c0dd0e0b6c283c1d365ab23c6ea}},
  note = {Source revision 3ad5576aaa2c8c0dd0e0b6c283c1d365ab23c6ea}
}

@article{unikp_paper,
  title = {{UniKP: a unified framework for the prediction of enzyme kinetic parameters}},
  author = {Yu, Han and Deng, Huaxiang and He, Jiahui and others},
  journal = {Nature Communications},
  year = {2023},
  doi = {10.1038/s41467-023-44113-1},
  url = {https://doi.org/10.1038/s41467-023-44113-1}
}
```
