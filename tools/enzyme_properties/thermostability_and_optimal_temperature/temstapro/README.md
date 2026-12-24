# TemStaPro

## What It Does

**TemStaPro** is a protein language model framework that predicts enzyme thermostability as calibrated probabilities across nine discrete temperature thresholds from 40 °C to 80 °C (in 5 °C steps). Rather than compressing stability into a single noisy $T_m$ number, this multi-threshold profile reveals the specific temperature window where a candidate transitions from stable to unfolded, making it practical for classifying mesophilic, thermophilic, and hyperthermophilic enzymes and evaluating mutant series.

**Supported operations in ZymeKit:**
- `operation="predict"` (default): extracts mean-pooled `Rostlab/prot_t5_xl_uniref50` embeddings and runs the 45 MLP classifiers (5 seeds per threshold across 40–80 °C).
- `operation="inspect_report"`: checks exported TemStaPro threshold grids for monotonicity clashes and optional clash-code verification against `results.py`.

**Scientific use cases:**
- Classifying enzyme candidates as mesophilic, thermophilic, or hyperthermophilic.
- Identifying temperature thresholds where stability drops across a mutant series.
- Auditing exported TemStaPro JSON reports for monotonicity clashes (`operation="inspect_report"`).

## How It Works

Thermostability screening in biocatalysis often requires knowing whether an enzyme remains stable above a target process temperature rather than predicting an exact calorimetric melting point. TemStaPro encodes each sequence once using frozen, mean-pooled ProtT5-XL-UniRef50 embeddings and feeds that vector into nine separate 5-seed MLP classifier ensembles calibrated at 40, 45, 50, 55, 60, 65, 70, 75, and 80 °C. It then derives left-hand and right-hand stability ranges and raises a clash flag whenever rounded threshold predictions behave non-monotonically with temperature.

For each threshold temperature $T \in \{40, 45, \dots, 80\}\,^{\circ}\text{C}$, a 5-seed MLP ensemble outputs the mean stability probability:

$$
\hat{p}(T) = \frac{1}{5} \sum_{s=1}^{5} \sigma\!\left(f_{T,s}(\mathbf{e}_{\text{ProtT5}})\right)
$$

A clash flag is raised whenever rounded stability calls are non-monotone with respect to $T$.

**Original repository:** [https://github.com/ievapudz/TemStaPro](https://github.com/ievapudz/TemStaPro)

## Installation & Model Weights

Use a Python environment with PyTorch, `transformers`, and `sentencepiece`:

```bash
bash install.sh --check
```

To install the Python requirements into an existing environment prefix:

```bash
TOOL_PREFIX=/path/to/env bash install.sh
```

Set `TEMSTAPRO_DATA` to the TemStaPro directory containing `weight/mean_major_imbal-{threshold}_s{seed}.pt` (45 files). The ProtT5-XL-UniRef50 backbone is resolved from `PROTT5_DATA` if set, otherwise `TEMSTAPRO_DATA/prot_t5_xl_uniref50`, otherwise sibling `Rostlab--prot_t5_xl_uniref50`.

**Local environment (this machine):**
- Python interpreter: `/mnt/data2024/zhqin/miniforge3/envs/zymeforge/bin/python`
- Assets / weights path: `/data2026/public/ZymeScientist/models/active/TemStaPro`

## Quickstart

Run `temstapro` through the unified `zymekit` Python API, the unified CLI, or the standalone `api.py`:

```python
# Unified Python API (from repository root)
import zymekit
from pathlib import Path
import json

request = json.loads(Path("tools/enzyme_properties/thermostability_and_optimal_temperature/temstapro/examples/request.json").read_text()) if Path("tools/enzyme_properties/thermostability_and_optimal_temperature/temstapro/examples/request.json").exists() else {}
result = zymekit.run("temstapro", **request)
```

```bash
# Unified CLI (from repository root)
python3 zymekit.py run temstapro --input tools/enzyme_properties/thermostability_and_optimal_temperature/temstapro/examples/request.json
```

```bash
# Standalone API (from this tool directory)
python3 api.py < examples/request.json
```

Interactive notebook: [example.ipynb](example.ipynb).

## Parameters & Outputs

| Argument | Type | Required | Default | Description |
|---|---|---|---|---|
| `operation` | `predict` \| `inspect_report` | No | `"predict"` | Run pretrained TemStaPro inference ('predict') or validate an exported report ('inspect_report'). |
| `sequence` | `string` | No | — | Protein amino-acid sequence for operation='predict'. Whitespace and gaps ('-') are stripped; U, Z, and O are mapped to X. |
| `device` | `cpu` \| `auto` \| `cuda` | No | `"cpu"` | Compute device for TemStaPro inference. Explicit 'cuda' fails if unavailable; 'auto' falls back to CPU. |
| `report` | `string` | No | — | For operation='inspect_report': exported JSON array containing threshold_predictions entries. |
| `require_complete` | `boolean` | No | `true` | For operation='inspect_report': require all nine release thresholds (40 to 80 °C in 5 °C steps). |
| `verify_reference` | `boolean` | No | `false` | For operation='inspect_report': cross-check clash detection against the reviewed original results.py module. |

| Output Field | Type | Description |
|---|---|---|

## Limitations & Troubleshooting

**Hardware requirements**

ProtT5-XL-UniRef50 is ~11 GB on disk. GPU execution uses fp16 for the encoder and is strongly recommended for batches or long sequences. CPU execution uses fp32 and requires ~16 GB free RAM.

- Single-sequence mean-pooled embeddings do not capture pH, buffer composition, or quaternary assembly effects.
- Very long sequences increase ProtT5 memory consumption quadratically in attention.
- fp32 (CPU) vs fp16 (CUDA) ProtT5 execution can introduce small score differences.

- `Set TEMSTAPRO_DATA`: export `TEMSTAPRO_DATA` pointing to the directory containing `weight/`.
- `Missing local ProtT5-XL-UniRef50 weights`: set `PROTT5_DATA` or place `Rostlab--prot_t5_xl_uniref50` beside `TEMSTAPRO_DATA`.
- `Requested CUDA device is unavailable`: pass `device="cpu"` or `device="auto"`.

## Sources, License, and Citation

### Sources

```yaml
references:
- https://github.com/ievapudz/TemStaPro
- https://github.com/ievapudz/TemStaPro/tree/25d5b69df8d017a6e914402f4554d1b637c106f7
- https://github.com/ievapudz/TemStaPro/blob/25d5b69df8d017a6e914402f4554d1b637c106f7/README.md
- https://github.com/ievapudz/TemStaPro/blob/25d5b69df8d017a6e914402f4554d1b637c106f7/LICENCE.md
- https://doi.org/10.1093/bioinformatics/btae157
```

### License

```yaml
data: unverified
redistribution: The original MIT License carries a 2023 copyright notice for Ieva
  Pudžiuvelytė. Retain its copyright and permission notices with copies. External
  language models, research datasets and third-party libraries require separate rights
  review.
reference: https://github.com/ievapudz/TemStaPro/blob/25d5b69df8d017a6e914402f4554d1b637c106f7/LICENCE.md
software: MIT
weights: unverified
```

### Citation

```bibtex
@misc{temstapro,
  title = {{TemStaPro}},
  howpublished = {\url{https://github.com/ievapudz/TemStaPro/tree/25d5b69df8d017a6e914402f4554d1b637c106f7}},
  note = {Software repository ievapudz/TemStaPro, revision 25d5b69df8d017a6e914402f4554d1b637c106f7}
}

@article{pudziuvelyte_temstapro_2024,
  author = {Pud{\v z}iuvelyt{\. e}, Ieva and Olechnovi{\v c}, Kliment and Godliauskaite, Egle and Sermokas, Kristupas and Urbaitis, Tomas and Gasiunas, Giedrius and Kazlauskas, Darius},
  title = {{TemStaPro}: protein thermostability prediction using sequence representations from protein language models},
  journal = {Bioinformatics},
  volume = {40},
  number = {4},
  pages = {btae157},
  year = {2024},
  doi = {10.1093/bioinformatics/btae157}
}
```
