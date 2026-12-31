# TemStaPro

![TemStaPro Banner](assets/banner.jpg)

**TemStaPro** is a protein language model framework that predicts enzyme thermostability as calibrated probabilities across nine discrete temperature thresholds from 40 °C to 80 °C in 5 °C increments. Rather than compressing stability into a single scalar melting point, this multi-threshold profile reveals the temperature window over which a protein transitions from stable to unfolded.

TemStaPro encodes each amino-acid sequence once using frozen, mean-pooled `Rostlab/prot_t5_xl_uniref50` embeddings $\mathbf{e}_{\text{ProtT5}}$ and scores that vector with nine separate 5-seed multilayer perceptron (MLP) classifier ensembles (45 classifiers in total), one per threshold $T \in \{40, 45, \dots, 80\}\,^{\circ}\text{C}$. Each ensemble averages five seed probabilities and derives left-hand and right-hand stability ranges while flagging non-monotonic threshold clashes:

$$
\hat{p}(T) = \frac{1}{5} \sum_{s=1}^{5} \sigma\!\left(f_{T,s}(\mathbf{e}_{\text{ProtT5}})\right)
$$

In enzyme discovery and engineering, TemStaPro is used to classify candidates as mesophilic, thermophilic, or hyperthermophilic, verify whether an enzyme is predicted to remain stable above a target process temperature, and track stability shifts across mutant series.

**In ZymeKit:** This wrapper runs pretrained TemStaPro inference (`operation="predict"`) using ProtT5-XL-UniRef50 embeddings and all 45 MLP threshold classifiers across 40–80 °C. It also inspects exported TemStaPro JSON threshold grids for monotonicity clashes and optional reference clash-code verification (`operation="inspect_report"`).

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

## Quickstart

Run via the unified CLI (`--example` or `--file`) or standalone `api.py`:

```bash
python zymekit.py run temstapro --example
python zymekit.py run temstapro --file tools/enzyme_properties/thermostability_and_optimal_temperature/temstapro/examples/request.json
```

```python
import json
from api import run

result = run(**json.load(open("examples/request.json")))
print(result)
```

Standalone execution from this toolkit directory:

```bash
cd tools/enzyme_properties/thermostability_and_optimal_temperature/temstapro
python api.py < examples/request.json
```

Interactive walkthrough: [`example.ipynb`](example.ipynb).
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

## Sources & Citation

**Source**:
- https://github.com/ievapudz/TemStaPro
- https://doi.org/10.1093/bioinformatics/btae157
- https://doi.org/10.5281/zenodo.7743637

**License**: MIT

**Citation**:
```bibtex
@article{pudziuvelyte2024temstapro,
  author = {Pud{\v z}iuvelyt{\. e}, Ieva and Olechnovi{\v c}, Kliment and Godliauskaite, Egle and Sermokas, Kristupas and Urbaitis, Tomas and Gasiunas, Giedrius and Kazlauskas, Darius},
  title = {{TemStaPro}: protein thermostability prediction using sequence representations from protein language models},
  journal = {Bioinformatics},
  volume = {40},
  number = {4},
  pages = {btae157},
  year = {2024},
  doi = {10.1093/bioinformatics/btae157},
  url = {https://doi.org/10.1093/bioinformatics/btae157}
}
```
